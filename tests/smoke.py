import json, subprocess, shutil, tempfile, zipfile, re
from pathlib import Path
from PIL import Image
from html.parser import HTMLParser
r=Path(__file__).resolve().parents[1]; data=lambda root:json.loads((root/'dist/index.json').read_text())
def build(root,ok=True):
 p=subprocess.run(['python','scripts/build.py'],cwd=root,capture_output=True,text=True)
 assert (p.returncode==0)==ok,(p.stdout,p.stderr);return p
build(r);base=data(r); assert len(base)==50 and all(n['category']=='journal' and n['cover'] for n in base)
assert len(list((r/'content/journal').glob('*.html')))==50
assert all((r/'dist'/n['route'].strip('/')/'index.html').is_file() for n in base)
assert 'url=/workshop/' in (r/'dist/knowledge/index.html').read_text()
assert '最近内容' not in (r/'dist/index.html').read_text()
assert 'data-theme="graphite"' in (r/'dist/workshop/index.html').read_text()
assert 'data-theme="manga"' in (r/'dist/journal/index.html').read_text()
# all references in rendered index must exist (except external)
from urllib.parse import urlsplit,unquote
class Scan(HTMLParser):
 def handle_starttag(self,tag,attrs):
  for k,v in attrs:
   if k in ('href','src','data-animated') and v and v.startswith('/') and not v.startswith('//'):
    path=r/'dist'/unquote(urlsplit(v).path).lstrip('/')
    if path.is_dir():path=path/'index.html'
    assert path.is_file(),(tag,k,v)
for f in ['index.html','journal/index.html','workshop/index.html','all/index.html']:
 Scan().feed((r/'dist'/f).read_text())
with tempfile.TemporaryDirectory() as d:
 t=Path(d)/'site';shutil.copytree(r,t,ignore=shutil.ignore_patterns('dist','__pycache__','.git'));w=t/'content/workshop';j=t/'content/journal';
 raw='<!doctype html><html><head><title>测试知识手记</title><meta name="blog:tags" content="数学,AI"></head><body>正文</body></html>'
 (w/'sample.html').write_text(raw,encoding='utf-8'); pack=w/'demo';pack.mkdir();(pack/'index.html').write_text('<html><head><title>动画实验</title></head><body><img src="cover.gif"></body></html>');Image.new('RGB',(20,20),'white').save(pack/'cover.gif',save_all=True,append_images=[Image.new('RGB',(20,20),'black')],duration=200,loop=0)
 (w/'explicit.html').write_text('<html><head><title>明确封面</title><meta name="blog:cover" content="/assets/visual/journal/banner.webp"></head><body>测试</body></html>')
 (w/'fallback.html').write_text('<html><head><title>缺失封面</title><meta name="blog:cover" content="/bad.png"></head><body>测试</body></html>')
 (w/'no-cover.html').write_text('<html><head><title>无封面</title><meta name="blog:cover" content="none"></head><body>测试</body></html>')
 build(t); n={n['slug']:n for n in data(t)};assert len(n)==55;assert n['sample']['cover_source']=='tag';assert n['demo']['cover_source']=='package' and n['demo']['cover_animation'].endswith('/cover.gif');assert (t/'dist'/n['demo']['cover'].lstrip('/')).exists();assert n['explicit']['cover_source']=='explicit';assert n['fallback']['cover_source']=='default';assert n['no-cover']['cover']=='';assert (t/'dist/p/sample/index.html').read_text()==raw;assert all(n[x['slug']]['cover']==x['cover'] for x in base)
 shutil.move(w/'sample.html',j/'sample.html');build(t);n2={n['slug']:n for n in data(t)};assert n2['sample']['category']=='journal' and n2['sample']['route']==n['sample']['route'];(j/'sample.html').unlink();build(t);assert not (t/'dist/p/sample').exists()
 (w/'bad.html').write_text('<html><head><title>Bad</title></head><body><img src="missing.png"></body></html>');build(t,False);assert (t/'dist/p/demo/index.html').exists()
 (w/'bad.html').unlink();(j/'explicit.html').write_text(raw);build(t,False)
print('PASS: 50 routes; home + 2 themes; links/assets; single HTML; package; GIF poster; explicit/tag/default/no-cover; stable artwork; move/delete; missing asset and duplicate slug validation')
