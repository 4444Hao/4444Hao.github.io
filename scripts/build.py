"""Drop-to-Publish: build static files from HTML content; no source writes."""
from __future__ import annotations
import html, json, os, re, shutil, subprocess, tempfile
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
E=lambda v:html.escape(str(v),quote=True)

def stamp(s):
    if not s:return None
    d=datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=TZ)

def date_label(s):return stamp(s).astimezone(TZ).strftime('%Y-%m-%d') if s else ''

def git_date(p,first=False):
    try:
        args=['git','log','--format=%aI']+(['--follow','--diff-filter=A'] if first else ['-1'])+['--',str(p.relative_to(ROOT))]
        lines=subprocess.check_output(args,cwd=ROOT,stderr=subprocess.DEVNULL,text=True).splitlines()
        return lines[-1 if first else 0] if lines else ''
    except (OSError,subprocess.CalledProcessError):return ''

class Scan(HTMLParser):
    def __init__(self,raw):
        super().__init__();self.meta={};self.title=[];self.text=[];self.resources=[];self.in_title=False;self.in_body=False;self.skip=0;self.feed(raw);self.close()
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='title':self.in_title=True
        if tag=='body':self.in_body=True
        if tag in ('script','style','template'):self.skip+=1
        if tag=='meta' and a.get('name') and a.get('content') is not None:self.meta[a['name'].lower()]=a['content']
        if tag in ('img','script','iframe','audio','video','source','track','embed','input') and a.get('src'):self.resources.append(a['src'])
        if tag=='video' and a.get('poster'):self.resources.append(a['poster'])
        if tag=='link' and set(a.get('rel','').lower().split())&{'stylesheet','icon','preload','modulepreload','manifest'} and a.get('href'):self.resources.append(a['href'])
        if tag=='object' and a.get('data'):self.resources.append(a['data'])
    def handle_endtag(self,tag):
        if tag=='title':self.in_title=False
        if tag=='body':self.in_body=False
        if tag in ('script','style','template'):self.skip=max(0,self.skip-1)
    def handle_data(self,data):
        if self.in_title:self.title.append(data)
        if self.in_body and not self.skip:self.text.append(data)

def valid_slug(slug):
    return bool(slug and slug not in ('.','..') and not slug.startswith('.') and not slug.endswith(('.', ' ')) and not any(c in '/\\:?#%<>|*"' or ord(c)<32 for c in slug) and len(slug.encode('utf-8'))<=180 and not re.fullmatch(r'(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?',slug))

def discover():
    entries=[]; seen=set()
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
            raw=p.read_text(encoding='utf-8-sig'); scan=Scan(raw); m=scan.meta
            if m.get('blog:status','published').lower()=='draft':continue
            if m.get('blog:status','published').lower()!='published':raise ValueError(f'未知 blog:status: {p}')
            slug=m.get('blog:slug') or (item.name if item.is_dir() else p.stem)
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
            # Legacy unknown original writing date stays unknown. New content uses Git only if available.
            date=m.get('blog:date') or ('' if legacy else git_date(p,True))
            updated=m.get('blog:updated') or ('' if legacy else git_date(p)) or date
            for d in (date,updated):
                if d:stamp(d)
            title=' '.join(''.join(scan.title).split()) or slug
            text=' '.join(' '.join(scan.text).split())
            summary=m.get('description') or (text[:120]+('…' if len(text)>120 else ''))
            entries.append(dict(slug=slug,title=title,category=category,summary=summary,tags=tags,date=date,updated=updated,route=route,legacy=legacy,legacy_type=m.get('blog:legacy-type',''),provenance=m.get('blog:provenance',''),source_note=m.get('blog:source-note',''),order=int(m.get('blog:order',1000000)),source=p,item=item,raw=raw,resources=scan.resources,search=text[:12000]))
    entries.sort(key=lambda n:(-(stamp(n['updated']).timestamp() if n['updated'] else 0),n['order'],n['slug']))
    return entries

def page(title,body,path,current='',description=''):
    links=[('home','首页','/')]+[(k,v['title'],'/'+v['path']+'/') for k,v in CATS.items()]+[('all','归档','/all/'),('about','关于','/about/')]
    nav=''.join(f'<a href="{E(href)}"'+(' aria-current="page"' if k==current else '')+f'>{E(label)}</a>' for k,label,href in links)
    return TEMPLATE.substitute(title=E(f'{title} · {SITE["title"]}' if title else SITE['title']),description=E(description or SITE['description']),canonical=E(ORIGIN+path),brand=E(SITE['title']),nav=nav,body=body,github=E(SITE['github']))

def write(out,path,content):
    target=out/path.lstrip('/');target.parent.mkdir(parents=True,exist_ok=True);target.write_text(content,encoding='utf-8')

def record(n,heading='h2'):
    date=date_label(n['updated']); category=CATS[n['category']]['title']; tags=n['tags']
    taglinks=''.join(f'<a href="/all/?tag={quote(t,safe="")}#records">#{E(t)}</a>' for t in tags)
    search=' '.join([n['title'],n['summary'],category,n['legacy_type'],*tags,n['search']])
    return f'<li class="record" data-search="{E(search)}" data-tags="{E(json.dumps(tags,ensure_ascii=False))}"><div class="meta"><span>{E(category)}'+(f' / {E(n["legacy_type"])}' if n['legacy_type'] else '')+f'</span>{f"<time>{E(date)}</time>" if date else ""}</div><{heading}><a href="{E(n["route"])}">{E(n["title"])}</a></{heading}><p>{E(n["summary"])}</p><div class="tags">{taglinks}</div></li>'

def catalog(entries, title, desc='', extra=''):
    opts=''.join(f'<option value="{E(t)}">{E(t)} ({count})</option>' for t,count in sorted(Counter(t for n in entries for t in n['tags']).items()))
    empty='<p class="empty">这里还没有公开内容。新增 HTML 后将自动显示。</p>' if not entries else ''
    filters=f'<div class="filters"><label>搜索<input id="search" type="search" placeholder="标题、标签、正文关键词"></label><label>标签<select id="tag"><option value="">全部标签</option>{opts}</select></label></div><p class="muted" id="result-count" role="status">共 {len(entries)} 篇</p>' if entries else ''
    return f'<section class="page-head"><p class="eyebrow">Content index</p><h1 class="page-title">{E(title)}</h1><p class="sub">{E(desc)}</p></section>{extra}<section id="records">{filters}{empty}<ul class="records" data-catalog>{"".join(record(n) for n in entries)}</ul><p id="no-results" class="empty" hidden>没有匹配的内容。</p></section>'

def redirect(out,path,target):
    write(out,path.lstrip('/')+'index.html',f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={E(target)}"><link rel="canonical" href="{E(ORIGIN+target)}"><title>继续浏览</title></head><body><a href="{E(target)}">继续浏览</a></body></html>')

def rss(entries):
    r=ET.Element('rss',version='2.0');c=ET.SubElement(r,'channel')
    for k,v in [('title',SITE['title']),('link',ORIGIN+'/'),('description',SITE['description']),('language','zh-CN')]:ET.SubElement(c,k).text=v
    for n in entries[:20]:
        i=ET.SubElement(c,'item');
        for k,v in [('title',n['title']),('link',ORIGIN+n['route']),('guid',DEFAULT+n['route']),('description',n['summary'])]:ET.SubElement(i,k).text=v
        if ORIGIN!=DEFAULT:i.find('guid').set('isPermaLink','false')
        if n['updated']:ET.SubElement(i,'pubDate').text=format_datetime(stamp(n['updated']))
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

def build():
    entries=discover(); dest=ROOT/'dist'
    if dest.is_symlink():raise ValueError('dist 不可为符号链接')
    with tempfile.TemporaryDirectory(prefix='.build-',dir=ROOT) as tmp:
        out=Path(tmp)/'site';out.mkdir();shutil.copytree(ROOT/'assets',out/'assets');write(out,'.nojekyll','')
        paths=['/','/all/','/about/']
        cards=[]
        for i,(k,c) in enumerate(CATS.items(),1):
            group=[n for n in entries if n['category']==k];href='/'+c['path']+'/'
            cards.append(f'<a class="space" href="{href}"><span class="num">0{i} / {E(c["english"])}</span><h2>{E(c["title"])}</h2><p>{E(c["description"])}</p><span class="end"><span>{len(group)} 篇 · '+('已有内容' if group else '尚无内容')+'</span><span>→</span></span></a>')
            legacy_nav='<nav class="legacy-types" aria-label="历史文章类型">'+''.join(f'<a href="/{v}/">{E(t)} · {sum(n["legacy_type"]==t for n in group)}</a>' for t,v in LEGACY.items())+'</nav>' if k=='journal' else ''
            write(out,href+'index.html',page(c['title'],catalog(group,c['title'],c['description'],legacy_nav),href,k));paths.append(href)
        home=f'<section class="hero"><p class="eyebrow">Personal digital space / 个人数字空间</p><h1>{E(SITE["description"])}</h1><p class="sub">从文字记录出发，向知识与创造延伸。</p><img class="hero-image" src="/assets/wind-in-trees.webp" alt="风中的绿树与草地" width="2125" height="740"></section><section class="spaces" aria-label="三个内容空间">{"".join(cards)}</section><section><header class="section-head"><h2>最近内容</h2><a href="/all/">全部 {len(entries)} 篇 →</a></header><ul class="records">{"".join(record(n,"h3") for n in entries[:6])}</ul></section>'
        write(out,'index.html',page('',home,'/','home'))
        write(out,'all/index.html',page('归档',catalog(entries,'全部内容','可按关键词与标签检索。'),'/all/','all'))
        write(out,'about/index.html',page('关于','<section class="about"><p class="eyebrow">About</p><h1 class="page-title">关于这个空间</h1><p>走心旁白保存历史文字；知识手记沉淀学习与实践；数字工坊展示独立网页与作品。</p><p>网站采用 HTML-first 与投放即发布的维护方式，通过 GitHub Actions 自动构建静态页面。无需数据库。</p></section>','/about/','about'))
        write(out,'404.html',page('未找到','<section class="page-head"><h1>这页暂时不在这里。</h1><p><a href="/">返回首页</a> · <a href="/all/">浏览归档</a></p></section>','/404.html'))
        for typ,p in LEGACY.items():
            group=[n for n in entries if n['legacy_type']==typ]; href='/'+p+'/'
            write(out,href+'index.html',page(typ,catalog(group,typ,'走心旁白 · 历史分类','<p><a href="/journal/">← 返回走心旁白</a></p>'),href,'journal'));paths.append(href)
            # Old paginated URLs remain resolvable; the new full index contains the same records.
            for i in range(2, (len(group)+9)//10+1):redirect(out,f'{href}page/{i}/',href+'#records')
        for i in range(2,max(5,(len(entries)+9)//10)+1):
            redirect(out,f'/all/page/{i}/','/all/#records');redirect(out,f'/page/{i}/','/all/#records')
        for n in entries:
            target=out/ unquote(n['route']).lstrip('/')
            if target.exists():raise ValueError(f'输出路径冲突: {n["route"]}')
            if n['item'].is_dir():shutil.copytree(n['item'],target,ignore=shutil.ignore_patterns('.git','.gitkeep','__pycache__','.DS_Store','Thumbs.db'))
            else:target.mkdir(parents=True);shutil.copyfile(n['source'],target/'index.html')
            # Keep arbitrary new HTML byte-identical. Only migrated legacy gets host-specific canonical.
            if n['legacy']:
                f=target/'index.html'; raw=f.read_text(encoding='utf-8'); raw=raw.replace('</head>',f'<link rel="canonical" href="{E(ORIGIN+n["route"])}"></head>',1);f.write_text(raw,encoding='utf-8')
            paths.append(n['route'])
        public=[{k:v for k,v in n.items() if k not in ('source','item','raw','resources','search','order')} for n in entries]
        write(out,'index.json',json.dumps(public,ensure_ascii=False,indent=2)+'\n');write(out,'feed.xml',rss(entries))
        s=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
        for p in paths:ET.SubElement(ET.SubElement(s,'url'),'loc').text=ORIGIN+p
        write(out,'sitemap.xml',ET.tostring(s,encoding='unicode',xml_declaration=True));write(out,'robots.txt',f'User-agent: *\nAllow: /\nSitemap: {ORIGIN}/sitemap.xml\n')
        check_resources(out,entries)
        # Publish only after complete validation; prior local dist survives validation failures.
        if dest.exists():shutil.rmtree(dest)
        shutil.move(str(out),str(dest))
    print('Built:',len(entries),'public HTML entries;',', '.join(f'{k}={sum(n["category"]==k for n in entries)}' for k in CATS))

if __name__=='__main__':build()
