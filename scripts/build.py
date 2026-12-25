"""Drop-to-Publish: build static files from HTML content; no source writes."""
from __future__ import annotations
import html, json, os, re, shutil, subprocess, tempfile, hashlib
from PIL import Image
from cover_art import generated_cover
from collections import Counter
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime
from html.parser import HTMLParser
from pathlib import Path
from string import Template
from urllib.parse import quote, unquote, urlsplit, urljoin
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
SITE=json.loads((ROOT/'site.json').read_text(encoding='utf-8'))
CATS=SITE['categories']; LEGACY={'随笔':'essays','短记':'notes','摘录':'excerpts','专题整理':'collections'}
TZ=timezone(timedelta(hours=8))

def origin(s):
    p=urlsplit(s)
    if p.scheme not in ('https','http') or not p.hostname or p.username or p.password or p.path not in ('','/') or p.query or p.fragment: raise ValueError('BLOG_SITE_URL 必须是根域名网址')
    return s.rstrip('/')
DEFAULT=origin(SITE['url']); ORIGIN=origin(os.getenv('BLOG_SITE_URL',DEFAULT))
TEMPLATE=Template((ROOT/'templates/page.html').read_text(encoding='utf-8'))
HOME=Template((ROOT/'templates/home.html').read_text(encoding='utf-8'))
E=lambda v:html.escape(str(v),quote=True)

# Only the Pages deployment opts in. An empty site token disables collection.
ANALYTICS_TOKEN = SITE.get('cloudflare_web_analytics_token', '') if os.getenv('BLOG_ANALYTICS') == '1' else ''
BEACON_URL = 'https://static.cloudflareinsights.com/beacon.min.js'
ANALYTICS_CSP = f" {BEACON_URL}; connect-src 'self' https://cloudflareinsights.com" if ANALYTICS_TOKEN else ''


def stamp(s):
    if not s:return None
    d=datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=TZ)

def date_label(s):return stamp(s).astimezone(TZ).strftime('%Y-%m-%d') if s else ''

def git_date(path):
    """Only use an actual addition in the site's history, never an mtime."""
    if not (ROOT / '.git').exists():
        return ''
    def git(*args):
        return subprocess.check_output(
            ['git', '--no-optional-locks', '--literal-pathspecs', *args],
            cwd=ROOT, stderr=subprocess.DEVNULL, text=True, encoding='utf-8'
        ).strip()
    try:
        if git('rev-parse', '--is-shallow-repository') == 'true':
            return None
        lines = git('log', '--follow', '--diff-filter=A', '--format=%aI',
                    '--', path.relative_to(ROOT).as_posix()).splitlines()
        return lines[-1] if lines else ''
    except (OSError, subprocess.CalledProcessError):
        return None


def read_date(meta, field, path, *, strict):
    value = meta.get(field, '').strip()
    if value:
        try:
            stamp(value).astimezone(TZ)
        except (ValueError, OverflowError) as exc:
            message = f'{path.relative_to(ROOT)} 的 {field} 日期无效: {value!r}'
            if strict:
                raise ValueError(message) from exc
            print(f'Warning: {message}')
            return ''
    return value


def publication_order(entry):
    published = stamp(entry['published'])
    return (published is None, -published.timestamp() if published else 0,
            entry['order'], entry['slug'])

class Scan(HTMLParser):
    # Never treat an SVG tooltip, a template or a script literal as document metadata.
    excluded = {'script', 'style', 'template', 'svg', 'math', 'noscript'}

    def __init__(self, raw):
        super().__init__()
        self.meta = {}
        self.locations = {}
        self.title = []
        self.text = []
        self.prose = []
        self.in_chrome = 0
        self.resources = []
        self.in_title = self.in_body = False
        self.has_license_link = False
        self.head_start = None
        self.head_end = None
        self.skip = 0
        self.feed(raw)
        self.close()

    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if not self.skip and not self.in_body and self.head_end is None:
            if tag == 'link' and 'license' in (a.get('rel') or '').lower().split():
                self.has_license_link = True
            if tag == 'head':
                self.head_start = self.getpos()
            if tag == 'title' and not self.title:
                self.in_title = True
            if tag == 'meta' and a.get('name') and a.get('content') is not None:
                name = a['name'].strip().lower()
                self.meta[name] = a['content']
                self.locations.setdefault(name, []).append((self.getpos(), self.get_starttag_text()))
        if tag == 'body' and not self.skip:
            self.in_body = True
        if tag in ('nav', 'header', 'footer', 'h1'):
            self.in_chrome += 1
        if tag in self.excluded:
            self.skip += 1
        if tag in ('img','script','iframe','audio','video','source','track','embed','input') and a.get('src'):self.resources.append(a['src'])
        if tag=='video' and a.get('poster'):self.resources.append(a['poster'])
        if tag=='link' and set(a.get('rel','').lower().split())&{'stylesheet','icon','preload','modulepreload','manifest'} and a.get('href'):self.resources.append(a['href'])
        if tag=='object' and a.get('data'):self.resources.append(a['data'])
    def handle_endtag(self,tag):
        if tag == 'head' and self.head_start is not None and not self.skip and not self.in_body and self.head_end is None:
            self.head_end = self.getpos()
        if tag=='title':self.in_title=False
        if tag=='body' and not self.skip:self.in_body=False
        if tag in ('nav', 'header', 'footer', 'h1'):
            self.in_chrome = max(0, self.in_chrome - 1)
        if tag in self.excluded:self.skip=max(0,self.skip-1)
    def handle_data(self,data):
        if self.in_title:self.title.append(data)
        if self.in_body and not self.skip:
            self.text.append(data)
            if not self.in_chrome:
                self.prose.append(data)

def valid_slug(slug):
    return bool(slug and slug not in ('.','..') and not slug.startswith('.') and not slug.endswith(('.', ' ')) and not any(c in '/\\:?#%<>|*"' or ord(c)<32 for c in slug) and len(slug.encode('utf-8'))<=180 and not re.fullmatch(r'(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?',slug))

def discover(*, aligning=False):
    entries=[]; seen=set()
    old=ROOT/'content/notes'
    if old.exists() and any(not p.name.startswith(('.', '_')) for p in old.iterdir()):raise ValueError('旧 content/notes 仍有内容，请迁移至 content/workshop 后再构建')
    for category in CATS:
        folder=ROOT/'content'/category
        if not folder.is_dir():raise ValueError(f'缺少分类目录: {folder}')
        for item in sorted(folder.iterdir()):
            if item.name.startswith('.') or item.name.startswith('_'):continue
            if item.is_symlink():raise ValueError(f'不允许符号链接: {item}')
            if item.is_dir():
                p=item/'index.html'
                if not p.is_file():raise ValueError(f'网页包缺少 index.html: {item}')
                for sub in item.rglob('*'):
                    if sub.is_symlink():raise ValueError(f'不允许符号链接: {sub}')
            elif item.suffix.lower()=='.html':p=item
            else:raise ValueError(f'分类目录只接受 HTML 或网页包: {item}')
            raw=p.read_bytes(); scan=Scan(raw.decode('utf-8-sig')); m=scan.meta
            if m.get('blog:status','published').lower()=='draft':continue
            if m.get('blog:status','published').lower()!='published':raise ValueError(f'未知 blog:status: {p}')
            slug=m.get('blog:slug','').strip() or (item.name if item.is_dir() else p.stem)
            if not valid_slug(slug):raise ValueError(f'不合法的 slug: {slug!r}')
            key=slug.casefold()
            if key in seen:raise ValueError(f'重复 slug（全站唯一）: {slug}')
            seen.add(key)
            legacy=m.get('blog:legacy')=='true'
            if legacy and (not re.fullmatch(r'[a-z0-9-]+',slug) or m.get('blog:legacy-type') not in LEGACY):raise ValueError(f'无效历史文章标记: {p}')
            route=('/essays/' if legacy else '/p/')+quote(slug,safe='')+'/'
            tags=json.loads(m['blog:tags-json']) if 'blog:tags-json' in m else re.split('[,，]',m.get('blog:tags',''))
            if not isinstance(tags,list) or any(not isinstance(t,str) for t in tags):raise ValueError(f'标签格式错误: {p}')
            tags=list(dict.fromkeys(t.strip().lstrip('#') for t in tags if t.strip().lstrip('#')))
            # On migrated essays blog:date means "written on", not publication.
            strict = aligning and not legacy
            old_date = read_date(m, 'blog:date', p, strict=strict)
            published = read_date(m, 'blog:published', p, strict=strict)
            updated = read_date(m, 'blog:updated', p, strict=strict)
            if not legacy and not m.get('blog:published', '').strip():
                if m.get('blog:date', '').strip():
                    published = old_date
                else:
                    published = git_date(p)
                    if published is None and aligning:
                        raise ValueError(f'{p}: 无法核实 Git 首次加入时间，请检查完整历史或指定 blog:published')
                    published = published or ''
            if not published and not legacy and not aligning:
                print(f'Warning: {p.relative_to(ROOT)} 缺少有效发布日期，排在末尾。请运行 scripts/align.py 或填写 blog:published')
            date = old_date if legacy else published
            title = ' '.join(''.join(scan.title).split())
            if not title:
                print(f'Warning: {p.relative_to(ROOT)} 缺少文档标题 <title>，暂用 {slug}')
                title = slug
            content_type = m.get('blog:type', '').strip()
            if not content_type and not legacy and category == 'journal':
                content_type = '随笔'
            text=' '.join(' '.join(scan.text).split())
            summary=(m.get('description') or '').strip()
            if not summary and category=='journal':
                prose = ' '.join(' '.join(scan.prose).split())
                summary = prose[:120] + ('…' if len(prose) > 120 else '')
            entries.append(dict(
                slug=slug, title=title, category=category, summary=summary, tags=tags,
                date=date, published=published, updated=updated, route=route, legacy=legacy,
                legacy_type=m.get('blog:legacy-type',''), content_type=content_type,
                provenance=m.get('blog:provenance',''), source_note=m.get('blog:source-note',''),
                order=int(m.get('blog:order',1000000)), source=p, item=item,
                resources=scan.resources, search=text[:12000],
                cover_meta=m.get('blog:cover','')
            ))
            if aligning and not legacy:
                entries[-1].update(raw=raw, scan=scan)
    unknown = sum(n['legacy'] and not n['published'] for n in entries)
    if unknown and not aligning:
        print(f'提示: {unknown} 篇历史稿缺少首发日期，按原顺序置后，保留写作与更新记录。')
    entries.sort(key=publication_order)
    return entries

def page(title,body,path,current='',description=''):
    links=[(k,v['title'],'/'+v['path']+'/') for k,v in CATS.items()]
    if current=='all':current='journal-archive' 
    nav=''.join(f'<a href="{E(href)}"'+(' aria-current="page"' if k==current or (k=='journal' and current=='journal-archive') else '')+f'>{E(label)}</a>' for k,label,href in links)
    return TEMPLATE.substitute(analytics_csp=ANALYTICS_CSP, title=E(f'{title} · {SITE["title"]}' if title else SITE['title']),description=E(description or SITE['description']),canonical=E(ORIGIN+path),brand=E(SITE['title']),nav=nav,body=body,github=E(SITE['github']),theme=E(CATS.get(current,{}).get('theme','manga')),section=E(current))

def write(out,path,content):
    target=out/path.lstrip('/');target.parent.mkdir(parents=True,exist_ok=True);target.write_text(content,encoding='utf-8')

COVER_EXT={'.webp','.png','.jpg','.jpeg','.gif','.svg'}

def choose_cover(out,n):
    """Resolve a local explicit cover, package cover, then deterministic art pool."""
    m=n['cover_meta'].strip(); route=n['route']; category=n['category']
    if m.lower()=='none':return '', '', 'none'
    def resolve(ref):
        if not ref or urlsplit(ref).scheme or urlsplit(ref).netloc:return None
        dest=urlsplit(urljoin(route,ref)).path
        # Restrict covers to public assets or this entry's own package.
        if not (dest.startswith('/assets/') or dest.startswith(route)):return None
        f=out/unquote(dest).lstrip('/')
        if not f.resolve().is_relative_to(out.resolve()) or not f.is_file() or f.suffix.lower() not in COVER_EXT:return None
        return dest,f
    candidates=[]
    if m:
        hit=resolve(m)
        if hit:candidates.append((*hit,'explicit'))
        else:print(f'Warning: invalid/missing cover for {n["slug"]}: {m}; using fallback')
    if not candidates and n['item'].is_dir():
        for name in ('cover.webp','cover.png','cover.jpg','cover.jpeg','cover.gif','cover.svg'):
            hit=resolve(name)
            if hit:candidates.append((*hit,'package'));break
    if not candidates and category=='workshop':
        return generated_cover(out,n)
    if not candidates:
        root=out/'assets/visual'/category/'covers'
        tags={t.casefold() for t in n['tags']}
        groups=SITE.get('cover_tags',{}).get(category,{})
        matches=[(len(tags&{x.casefold() for x in ts}),group) for group,ts in groups.items()]
        ranked=[group for score,group in sorted(matches,key=lambda x:-x[0]) if score>0]+['default']
        for group in ranked:
            pool=sorted(f for f in (root/group).glob('*') if f.is_file() and f.suffix.lower() in COVER_EXT)
            if pool:
                # Rendezvous hashing: stable across builds, minimal changes when adding assets.
                f=max(pool,key=lambda x:hashlib.sha256((n['slug']+'|'+x.name).encode()).digest())
                candidates.append(('/'+f.relative_to(out).as_posix(),f,'tag' if group!='default' else 'default'));break
    if not candidates:return '', '', 'none'
    url,f,kind=candidates[0]
    if f.suffix.lower() in ('.gif','.webp','.png'):
        try:
            with Image.open(f) as im:
                if getattr(im,'is_animated',False):
                    key=hashlib.sha256(f.read_bytes()).hexdigest()[:24]; poster=out/'assets/generated/posters'/f'{key}.webp'
                    poster.parent.mkdir(parents=True,exist_ok=True)
                    im.seek(0); frame=im.convert('RGBA');frame.thumbnail((480,280));frame.save(poster,'WEBP',quality=85)
                    return '/'+poster.relative_to(out).as_posix(),url,kind
        except (OSError,ValueError) as exc:
            print(f'Warning: thumbnail cannot be decoded: {f.name}: {exc}')
            return generated_cover(out,n) if category=='workshop' else ('','','none')
    return url,'',kind

def record(n,heading='h2',base='/all/'):
    date=date_label(n['published']); category=CATS[n['category']]['title']; tags=n['tags']
    if not date and n['legacy']:
        if n['date']:
            date = '写于 ' + date_label(n['date'])
        elif n['updated']:
            date = '更新 ' + date_label(n['updated'])
    taglinks=''.join(f'<a href="{E(base)}?tag={quote(t,safe="")}#records">#{E(t)}</a>' for t in tags)
    search=' '.join([n['title'],n['summary'],category,n['legacy_type'],n['content_type'],*tags,n['search']])
    cover=n.get('cover',''); anim=n.get('cover_animation','')
    thumb=(f'<a class="thumb" href="{E(n["route"])}" tabindex="-1" aria-hidden="true"><img src="{E(cover)}" alt="" loading="lazy" width="240" height="130"'+(f' data-animated="{E(anim)}"' if anim else '')+'></a>') if cover else ''
    typ=n['legacy_type'] or n['content_type']
    type_names={'note':'知识手记','research':'学术探索','guide':'技术实践','project':'项目','experiment':'实验','art':'数字艺术'}
    meta=E(type_names.get(typ,typ) or category)
    summary_html=f'<p>{E(n["summary"])}</p>' if n['summary'] else ''
    return f'<li class="record{ "" if cover else " no-cover"}" data-search="{E(search)}" data-tags="{E(json.dumps(tags,ensure_ascii=False))}" data-type="{E(typ)}">{thumb}<div class="record-body"><{heading}><a href="{E(n["route"])}">{E(n["title"])}</a></{heading}>{summary_html}</div><div class="meta"><span>{meta} {E(date)}</span><div class="tags">{taglinks}</div></div></li>'

def catalog(entries, title, desc='', extra='', current='', all_entries=None, path='/all/'):
    counts=Counter(t for n in entries for t in n['tags'])
    opts=''.join(f'<option value="{E(t)}">{E(t)} ({count})</option>' for t,count in sorted(counts.items()))
    types=Counter(n['legacy_type'] or n['content_type'] for n in entries if n['legacy_type'] or n['content_type'])
    names={'note':'知识手记','research':'学术探索','guide':'技术实践','project':'项目','experiment':'实验','art':'数字艺术'}
    type_options=''.join(f'<option value="{E(t)}">{E(names.get(t,t))} ({c})</option>' for t,c in sorted(types.items()))
    type_filter=f'<label>类型<select id="kind"><option value="">全部类型</option>{type_options}</select></label>' if types else ''
    empty=('<div class="empty workshop-empty" role="status"><div>~/workshop</div><div>&gt; ls</div><div class="empty-count">0 entries</div><div aria-hidden="true">&gt; <span class="cursor">_</span></div><span class="sr-only">暂无内容。</span></div>' if current=='workshop' else '<p class="empty">暂无内容。</p>') if not entries else ''
    filters=f'<div class="filters"><label>搜索<input id="search" type="search" placeholder="标题、标签、正文关键词"></label><label>标签<select id="tag"><option value="">全部标签</option>{opts}</select></label>{type_filter}<label>每页<select id="page-size"><option value="8">8</option><option value="12">12</option><option value="24">24</option></select></label></div><p class="record-count" id="result-count" role="status">共 {len(entries)} 篇</p>' if entries else ''
    cfg=CATS.get(current,{})
    banner=cfg.get('banner')
    art=f'<img src="{E(banner)}" alt="">' if banner else ''
    en=f'<small>{E(cfg["english"].upper())}</small>' if cfg else ''
    banner_html=f'<section class="category-banner frame{ "" if art else " no-art"}">{art}<h1>{E(title)}{en}</h1></section>'
    if current=='workshop':
        art=f'<img src="{E(banner)}" alt="由原画衍生的石墨插画：桌前人物与房间中的奇异生物">' if banner else ''
        banner_html=f'<section class="category-banner workshop-banner frame{ "" if art else " no-art"}"><div class="workshop-heading"><h1>{E(title)}{en}</h1><span class="title-rule" aria-hidden="true"></span></div>{art}</section>'
    index_title='工作目录' if current=='workshop' else '内容索引'
    index_en='CATALOG' if current=='workshop' else 'INDEX'
    main=f'<div class="catalog-main frame">{banner_html if current not in CATS else ""}<section class="catalog-inner" id="records"><header class="section-head"><h2><span class="prompt-mark" aria-hidden="true">&gt;_</span> {index_title} <small>/ {index_en}</small></h2><span class="muted">{len(entries)} entries</span></header>{filters}{empty}<ul class="records" data-catalog>{"".join(record(n,base=path) for n in entries)}</ul><nav id="pagination" class="pagination" aria-label="分页" hidden></nav><p id="no-results" class="empty" hidden>没有匹配的内容。</p></section></div>'
    if current not in CATS:return '<div class="simple-index">'+main+'</div>'
    all_entries=all_entries if all_entries is not None else entries
    directories=''.join(f'<a href="/{E(v["path"])}/"'+(' aria-current="page"' if k==current else '')+f'><span>&gt; {E(v["title"])}</span><small>[{sum(n["category"]==k for n in all_entries):02d}]</small></a>' for k,v in CATS.items())
    tags=''.join(f'<a href="{E(path)}?tag={quote(t,safe="")}#records">#{E(t)} ({c})</a>' for t,c in counts.most_common(12))
    archive_link=f'<a href="/all/"><span>&gt; 归档</span><small>[{sum(n["category"]=="journal" for n in all_entries)}]</small></a>' if current=='journal' else ''
    side=f'<aside class="side"><section class="panel"><h2 class="panel-title">~/contents</h2><nav class="directory">{directories}{archive_link}</nav></section>'
    if current=='workshop' and types:
        extra='<nav class="legacy-types" aria-label="内容类型">'+''.join(f'<a href="{E(path)}?kind={quote(t,safe="")}#records"><span>{E(names.get(t,t))}</span><span>{c}</span></a>' for t,c in sorted(types.items()))+'</nav>' 
    if extra:side+=f'<section class="panel"><h2 class="panel-title">~/types</h2>{extra}</section>'
    if tags:side+=f'<section class="panel"><h2 class="panel-title">~/tags</h2><div class="tags-nav">{tags}</div></section>'
    if cfg.get('sidebar'):side+=f'<figure class="side-art-frame frame"><img class="side-art" src="{E(cfg["sidebar"])}" alt=""></figure>'
    return f'{banner_html}<div class="catalog-layout">{side}</aside>{main}</div>'

def redirect(out,path,target):
    write(out,path.lstrip('/')+'index.html',f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={E(target)}"><link rel="canonical" href="{E(ORIGIN+target)}"><title>继续浏览</title></head><body><a href="{E(target)}">继续浏览</a></body></html>')

def rss(entries):
    r=ET.Element('rss',version='2.0');c=ET.SubElement(r,'channel')
    for k,v in [('title',SITE['title']),('link',ORIGIN+'/'),('description',SITE['description']),('language','zh-CN')]:ET.SubElement(c,k).text=v
    for n in entries[:20]:
        i=ET.SubElement(c,'item');
        for k,v in [('title',n['title']),('link',ORIGIN+n['route']),('guid',DEFAULT+n['route']),('description',n['summary'])]:ET.SubElement(i,k).text=v
        if ORIGIN!=DEFAULT:i.find('guid').set('isPermaLink','false')
        if n['published']:ET.SubElement(i,'pubDate').text=format_datetime(stamp(n['published']))
        for t in [CATS[n['category']]['title'],*n['tags']]:ET.SubElement(i,'category').text=t
    ET.indent(r);return ET.tostring(r,encoding='unicode',xml_declaration=True)

def check_resources(out,entries):
    errors=[]
    for n in entries:
        for ref in n['resources']:
            u=urlsplit(ref)
            if not ref or ref.startswith(('#','//')) or u.scheme or u.netloc:continue
            path=unquote(urlsplit(urljoin(n['route'],ref)).path)
            target=out/path.lstrip('/')
            if target.is_dir():target=target/'index.html'
            if not target.is_file():errors.append(f'{n["source"].relative_to(ROOT)}: {ref}')
    if errors:raise ValueError('缺少本地 HTML 资源（多文件内容请使用网页包）:\n'+'\n'.join(errors))

class BeaconPlacement(HTMLParser):
    """Find the actual closing tag without rewriting scripts or serializing markup."""
    body_end = html_end = None
    installed = False

    def handle_starttag(self, tag, attrs):
        if tag == 'script' and (dict(attrs).get('src') or '').split('?')[0] == BEACON_URL:
            self.installed = True

    def handle_endtag(self, tag):
        if tag == 'body':
            self.body_end = self.getpos()
        elif tag == 'html':
            self.html_end = self.getpos()


def add_web_analytics(out, paths):
    if not re.fullmatch(r'[0-9a-fA-F]{32}', ANALYTICS_TOKEN):
        raise ValueError('Cloudflare Web Analytics 站点标识格式错误')
    # Catalog filtering and pagination change the URL within the same document.
    config = json.dumps({'token': ANALYTICS_TOKEN, 'spa': False})
    snippet = f"""<script type="module" src="{BEACON_URL}" data-cf-beacon='{config}'></script>"""
    # Only published entry points, excluding redirects and package internals.
    for route in paths:
        path = out / unquote(route).lstrip('/') / 'index.html'
        text = path.read_bytes().decode('utf-8')
        placement = BeaconPlacement()
        placement.feed(text)
        placement.close()
        if placement.installed:
            continue
        position = placement.body_end or placement.html_end
        if position:
            line, column = position
            lines = text.split('\n', line - 1)
            tail = lines[-1]
            lines[-1] = tail[:column] + snippet + tail[column:]
            text = '\n'.join(lines)
        else:
            text += snippet
        path.write_bytes(text.encode('utf-8'))


def build():
    entries=discover(); dest=ROOT/'dist'
    if dest.is_symlink():raise ValueError('dist 不可为符号链接')
    with tempfile.TemporaryDirectory(prefix='.build-',dir=ROOT) as tmp:
        out=Path(tmp)/'site';out.mkdir();shutil.copytree(ROOT/'assets',out/'assets');write(out,'.nojekyll','')
        paths=['/','/all/','/about/','/copyright/']
        # Copy every page/package first so cover resolution can inspect final public paths.
        for n in entries:
            target=out/ unquote(n['route']).lstrip('/')
            if target.exists():raise ValueError(f'输出路径冲突: {n["route"]}')
            if n['item'].is_dir():shutil.copytree(n['item'],target,ignore=shutil.ignore_patterns('.git','.gitkeep','__pycache__','.DS_Store','Thumbs.db'))
            else:target.mkdir(parents=True);shutil.copyfile(n['source'],target/'index.html')
            # Only migrated legacy gets a host-specific canonical before publishing.
            if n['legacy']:
                f=target/'index.html'; raw=f.read_text(encoding='utf-8'); raw=raw.replace('>个人数字空间</a>','>4444hao</a>').replace('<a href="/all/">归档</a></nav><article','<a href="/workshop/">数字工坊</a></nav><article').replace('</head>',f'<link rel="canonical" href="{E(ORIGIN+n["route"])}"></head>',1);f.write_text(raw,encoding='utf-8')
            paths.append(n['route'])
        for n in entries:
            n['cover'],n['cover_animation'],n['cover_source']=choose_cover(out,n)
        for k,c in CATS.items():
            group=[n for n in entries if n['category']==k];href='/'+c['path']+'/'
            types = Counter(n['legacy_type'] or n['content_type'] for n in group)
            legacy_nav='<nav class="legacy-types" aria-label="文章类型">'+''.join(f'<a href="/{v}/"><span>{E(t)}</span><span>{types[t]}</span></a>' for t,v in LEGACY.items())+'</nav>' if k=='journal' else ''
            write(out,href+'index.html',page(c['title'],catalog(group,c['title'],c['description'],legacy_nav,k,entries,href),href,k));paths.append(href)
        home=HOME.substitute(canonical=E(ORIGIN+'/'),**{k:E(v) for k,v in SITE['home'].items()})
        write(out,'index.html',home)
        redirect(out,'/knowledge/','/workshop/')
        journal_entries=[n for n in entries if n['category']=='journal']
        write(out,'all/index.html',page('归档',catalog(journal_entries,'走心旁白 · 归档'),'/all/','all'))
        redirect(out,'/archive/','/all/')
        write(out,'about/index.html',page('关于','<section class="about panel"><h1 class="page-title">4444hao</h1><p>走心旁白 · 数字工坊</p><p><a href="/feed.xml">RSS</a> · <a href="https://github.com/4444Hao">GitHub</a></p></section>','/about/','about'))
        rights=(ROOT/'templates/copyright.html').read_text(encoding='utf-8')
        write(out,'copyright/index.html',page('版权与使用说明',rights,'/copyright/','copyright','4444hao 的原创作品、第三方资源与授权联系方式。'))
        write(out,'404.html',page('未找到','<section class="page-head"><h1>页面未找到</h1><p><a href="/">返回首页</a> · <a href="/all/">浏览归档</a></p></section>','/404.html'))
        for typ,p in LEGACY.items():
            group=[n for n in journal_entries if (n['legacy_type'] or n['content_type'])==typ]; href='/'+p+'/'
            write(out,href+'index.html',page(typ,catalog(group,typ,'','', 'journal',entries,href),href,'journal'));paths.append(href)
            for i in range(2,max(2,(len(group)+9)//10)+1):redirect(out,f'{href}page/{i}/',href+'#records')
        for i in range(2,max(6,(len(entries)+9)//10)+1):
            redirect(out,f'/all/page/{i}/','/all/#records');redirect(out,f'/page/{i}/','/all/#records')
        public=[{k:v for k,v in n.items() if k not in ('source','item','resources','search','order','cover_meta')} for n in entries]
        write(out,'index.json',json.dumps(public,ensure_ascii=False,indent=2)+'\n');write(out,'feed.xml',rss(entries))
        s=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
        for p in paths:ET.SubElement(ET.SubElement(s,'url'),'loc').text=ORIGIN+p
        write(out,'sitemap.xml',ET.tostring(s,encoding='unicode',xml_declaration=True));write(out,'robots.txt',f'User-agent: *\nAllow: /\nSitemap: {ORIGIN}/sitemap.xml\n')
        check_resources(out,entries)
        if ANALYTICS_TOKEN:
            add_web_analytics(out, paths)
        for ref in [*SITE['home'].values(),*(c.get(k) for c in CATS.values() for k in ('banner','sidebar'))]:
            if ref and (not ref.startswith('/assets/') or not (out/ref.lstrip('/')).is_file()):raise ValueError(f'站点艺术素材不存在: {ref}')
        # Publish only after complete validation; prior local dist survives validation failures.
        if dest.exists():shutil.rmtree(dest)
        shutil.move(str(out),str(dest))
    print('Built:',len(entries),'public HTML entries;',', '.join(f'{k}={sum(n["category"]==k for n in entries)}' for k in CATS))

if __name__=='__main__':build()
