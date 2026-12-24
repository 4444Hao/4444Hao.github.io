"""Exercise the publishing commands on disposable HTML, including a multi-file app."""
from email.utils import parsedate_to_datetime
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


class PublicationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.site = Path(temp.name)
        for folder in ('scripts', 'templates', 'assets'):
            shutil.copytree(ROOT / folder, self.site / folder)
        shutil.copyfile(ROOT / 'site.json', self.site / 'site.json')
        self.journal = self.site / 'content/journal'
        self.workshop = self.site / 'content/workshop'
        self.journal.mkdir(parents=True)
        self.workshop.mkdir()
        self.dist = self.site / 'dist'

    def run_script(self, *args, script='align', code=0):
        result = subprocess.run([sys.executable, '-X', 'utf8', f'scripts/{script}.py', *args],
                                cwd=self.site, capture_output=True, encoding='utf-8')
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def entries(self):
        return json.loads((self.dist / 'index.json').read_text(encoding='utf-8'))

    def test_dates_and_types(self):
        sources = {
            'earlier': '<meta name="blog:date" content="2020-01-01T01:00:00Z">'
                       '<meta name="blog:updated" content="2025-01-03">',
            'later': '<meta name="blog:published" content="2020-01-01T10:00:00+08:00">'
                     '<meta name="blog:type" content="短记">',
            'old': '<meta name="blog:legacy" content="true"><meta name="blog:legacy-type" content="短记">'
                   '<meta name="blog:date" content="2019-03-01"><meta name="blog:updated" content="2025-01-05">',
            'draft': '<meta name="blog:status" content="draft">',
            'new': ''
        }
        for slug, meta in sources.items():
            (self.journal / f'{slug}.html').write_text(
                f'<head><title>{slug}</title>{meta}</head>'
                f'<body><nav>首页</nav><header><h1>{slug}</h1></header><p>测试</p></body>', encoding='utf-8')
        before = {p: p.read_bytes() for p in self.journal.iterdir()}
        self.run_script('--check', code=1)
        self.assertFalse(self.dist.exists())
        self.assertEqual(before, {p: p.read_bytes() for p in self.journal.iterdir()})
        self.assertIn('new.html', self.run_script(script='build'))
        self.assertEqual([n['slug'] for n in self.entries()[:2]], ['later', 'earlier'])
        self.assertFalse(self.entries()[-1]['published'])
        self.run_script()
        new, later, earlier, old = self.entries()
        self.assertEqual([n['slug'] for n in self.entries()], ['new', 'later', 'earlier', 'old'])
        self.assertEqual(new['content_type'], '随笔')
        self.assertEqual(new['summary'], '测试')
        self.assertFalse(new['updated'])
        self.assertEqual(old['date'], '2019-03-01')
        self.assertFalse(old['published'])
        for slug in ('draft', 'old'):
            path = self.journal / f'{slug}.html'
            self.assertEqual(path.read_bytes(), before[path])
        for section in ('journal', 'all', 'notes'):
            html = (self.dist / section / 'index.html').read_text(encoding='utf-8')
            self.assertLess(html.index(later['route']), html.index(old['route']))
            self.assertIn('2020-01-01', html)
            self.assertNotIn('2025-01-03', html)
        self.assertIn('<span>短记</span><span>2</span>', (self.dist / 'journal/index.html').read_text(encoding='utf-8'))
        feed = ET.parse(self.dist / 'feed.xml').findall('channel/item')
        self.assertEqual(parsedate_to_datetime(feed[2].findtext('pubDate')).year, 2020)
        self.assertIsNone(feed[-1].find('pubDate'))
        self.run_script('--update', 'earlier')
        revised = self.entries()[2]
        self.assertEqual(revised['published'], earlier['published'])
        self.assertNotEqual(revised['updated'], earlier['updated'])
        self.assertEqual(revised['route'], earlier['route'])

    def test_interactive_package_and_rename(self):
        folder = self.workshop / 'scene'
        folder.mkdir()
        page = folder / 'index.html'
        raw = ('\ufeff<html><head>\r\n<title>星图</title><script>const x="</head>";</script>'
               '<template><meta name="blog:slug" content="bad"></template>'
               '<style>canvas{display:block}</style>\r\n</head><body><svg><title>图标</title></svg>'
               '<canvas></canvas><script type="module" src="./app.js"></script></body></html>').encode()
        page.write_bytes(raw)
        module = b'import "./scene.js";'
        (folder / 'app.js').write_bytes(module)
        (folder / 'scene.js').write_bytes(b'export const scene = true;')
        (self.workshop / 'archive.html').write_text(
            '<head><title>Archive</title><meta name="blog:published" content="2001-01-01"></head>',
            encoding='utf-8')
        self.run_script()
        first = self.entries()[0]
        self.assertEqual((first['title'], first['route']), ('星图', '/p/scene/'))
        aligned = page.read_bytes()
        prefix, suffix = raw.split(b'</head><body>')
        title_note = ' <!-- 列表标题和浏览器标签页标题 -->'.encode()
        self.assertIn(title_note, aligned)
        self.assertTrue(aligned.replace(title_note, b'').startswith(prefix))
        self.assertTrue(aligned.endswith(b'</head><body>' + suffix))
        self.assertIn(b'<meta name="description" content=""> <!-- ', aligned)
        self.assertIn(b'<meta name="blog:cover" content=""> <!-- ', aligned)
        self.assertIn(b'<meta name="blog:slug" content="scene"> <!-- ', aligned)
        self.assertIn(f'<meta name="blog:published" content="{first["published"]}"> <!-- '.encode(), aligned)
        self.assertFalse(first['summary'])
        self.assertTrue(first['cover'])
        self.assertEqual(aligned, (self.dist / 'p/scene/index.html').read_bytes())
        self.assertEqual(module, (self.dist / 'p/scene/app.js').read_bytes())
        self.run_script('--check')
        folder.rename(self.workshop / 'renamed')
        self.run_script()
        self.assertEqual((self.workshop / 'renamed/index.html').read_bytes(), aligned)
        self.assertEqual(first, self.entries()[0])

    def test_omitted_tags(self):
        page = self.workshop / 'game.html'
        head = ('<meta charset=utf-8><title>扫雷</title>\r\n'
                '<script>const html = "<body></head></html>";</script>'
                '<style>main{display:grid}</style>')
        body = '<main><svg><title>图标</title></svg></main><script>play()</script>'
        raw = '\ufeff<!doctype html><html>' + head + body + '</html>'
        page.write_bytes(raw.encode())
        partial = self.journal / 'partial.html'
        partial.write_bytes(b'<head><title>Post</title><body class="post">Hello')
        self.run_script('--check', code=1)
        self.assertEqual(page.read_bytes(), raw.encode())
        self.run_script()
        result = page.read_bytes().decode()
        self.assertTrue(result.startswith('\ufeff<!doctype html><html><head>' + head.replace('</title>', '</title> <!-- 列表标题和浏览器标签页标题 -->')))
        self.assertTrue(result.endswith('</head><body>' + body + '</body></html>'))
        self.assertIn('name="blog:slug" content="game"', result)
        self.assertIn('name="blog:published"', result)
        self.assertIn('<title>Post</title> <!-- 列表标题和浏览器标签页标题 -->', partial.read_text(encoding='utf8'))
        self.assertTrue(partial.read_bytes().endswith(b'</head><body class="post">Hello</body>'))
        self.run_script('--check')
        self.assertEqual(page.read_bytes(), result.encode())

    def test_rights_on_first_registration(self):
        cases = {
            'own': '<meta name="blog:published" content="2022-01-02">',
            'guest': '<meta name="author" content="Guest">',
            'custom': '<meta name="blog:license" content="custom">',
            'linked': '<link rel="license" href="./terms.txt">',
            'notice': '<meta name="copyright" content="Original notice">',
            'existing': '<meta name="blog:slug" content="existing"><meta name="blog:published" content="2021-01-01">',
        }
        for slug, tags in cases.items():
            (self.workshop / f'{slug}.html').write_text(
                f'<head><title>{slug}</title>{tags}</head><body>Demo</body>', encoding='utf-8')
        self.run_script()
        self.run_script('--check')
        self.run_script('--update', 'existing')
        for slug, tags in cases.items():
            text = (self.workshop / f'{slug}.html').read_text(encoding='utf-8')
            self.assertIn(tags, text)
            if slug in ('guest', 'custom', 'notice'):
                self.assertNotIn(tags + ' <!--', text)
            if slug == 'own':
                self.assertIn('name="author" content="4444hao"', text)
                self.assertIn('Copyright © 2022 4444hao', text)
                self.assertEqual(text.count('all-rights-reserved'), 1)
            else:
                self.assertNotIn('all-rights-reserved', text)
                self.assertNotIn('Copyright ©', text)
        rights = (self.dist / 'copyright/index.html').read_text(encoding='utf-8')
        self.assertIn('THIRD_PARTY_NOTICES.md', rights)
        for section in ('journal', 'workshop'):
            self.assertIn('href="/copyright/"', (self.dist / section / 'index.html').read_text(encoding='utf-8'))
        self.assertIn('/copyright/', (self.dist / 'sitemap.xml').read_text(encoding='utf-8'))

    def test_invalid_date_and_rollback(self):
        page = self.journal / 'broken.html'
        page.write_bytes(b'<head><title>Test</title><meta name="blog:published" content="2025-02-31"></head>')
        self.assertIn('2025-02-31', self.run_script(script='build'))
        self.assertFalse(self.entries()[0]['published'])
        self.run_script(code=2)
        initial = b'<head><title>Test</title></head><body><img src="missing.png"></body>'
        page.write_bytes(initial)
        self.assertIn('missing.png', self.run_script(code=2))
        self.assertEqual(page.read_bytes(), initial)
        self.assertFalse(self.entries()[0]['published'])


if __name__ == '__main__':
    unittest.main()
