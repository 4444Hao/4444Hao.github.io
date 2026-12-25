import json, os, subprocess, shutil, tempfile, sys
from pathlib import Path
from PIL import Image
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
r=Path(__file__).resolve().parents[1]
def data(root):
 return json.loads((root/'dist/index.json').read_text(encoding='utf-8'))
def build(root,ok=True,analytics=False):
 env=dict(os.environ,BLOG_ANALYTICS='1' if analytics else '0')
 p=subprocess.run([sys.executable,'-X','utf8','scripts/build.py'],cwd=root,env=env,capture_output=True,encoding='utf-8')
 assert (p.returncode==0)==ok,(p.stdout,p.stderr);return p
build(r)
base=data(r)
assert base and len({n['slug'] for n in base}) == len(base)
assert all((r/'dist'/unquote(n['route'].strip('/'))/'index.html').is_file() for n in base)
assert all((r/'dist'/unquote(n['cover'].lstrip('/'))).is_file() for n in base if n['cover'])
assert 'url=/workshop/' in (r/'dist/knowledge/index.html').read_text(encoding='utf-8')
home=(r/'dist/index.html').read_text(encoding='utf-8')
assert 'data-catalog' not in home and '最近内容' not in home
for category, theme in [('journal','manga'),('workshop','graphite')]:
 page=(r/'dist'/category/'index.html').read_text(encoding='utf-8')
 assert f'data-theme="{theme}"' in page
 assert page.count('data-search=') == sum(n['category']==category for n in base)
# all references in rendered index must exist (except external)
class Scan(HTMLParser):
 def handle_starttag(self,tag,attrs):
  for k,v in attrs:
   if k in ('href','src','data-animated') and v and v.startswith('/') and not v.startswith('//'):
    path=r/'dist'/unquote(urlsplit(v).path).lstrip('/')
    if path.is_dir():path=path/'index.html'
    assert path.is_file(),(tag,k,v)
for f in ['index.html','journal/index.html','workshop/index.html','all/index.html']:
 Scan().feed((r/'dist'/f).read_text(encoding='utf-8'))
with tempfile.TemporaryDirectory() as d:
 t=Path(d)/'site';shutil.copytree(r,t,ignore=shutil.ignore_patterns('dist','__pycache__','.git','.preview','.build-*'));w=t/'content/workshop';j=t/'content/journal';
 raw='<!doctype html><html><head><title>测试知识手记</title><meta name="blog:tags" content="数学,AI"></head><body>正文</body></html>'
 (w/'sample.html').write_text(raw,encoding='utf-8')
 pack=w/'demo';pack.mkdir()
 (pack/'index.html').write_text('<html><head><title>动画实验</title></head><body><img src="cover.gif"></body></html>',encoding='utf-8')
 Image.new('RGB',(20,20),'white').save(pack/'cover.gif',save_all=True,append_images=[Image.new('RGB',(20,20),'black')],duration=200,loop=0)
 for slug,cover in [('explicit','/assets/visual/journal/banner.webp'),('fallback','/bad.png'),('no-cover','none')]:
  (w/f'{slug}.html').write_text(f'<html><head><title>{slug}</title><meta name="blog:cover" content="{cover}"></head><body>测试</body></html>',encoding='utf-8')
 build(t)
 n={n['slug']:n for n in data(t)}
 assert len(n)==len(base)+5
 assert n['sample']['cover_source']=='generated:geometry'
 assert n['demo']['cover_source']=='package' and n['demo']['cover_animation'].endswith('/cover.gif')
 assert (t/'dist'/n['demo']['cover'].lstrip('/')).exists()
 assert n['explicit']['cover_source']=='explicit'
 assert n['fallback']['cover_source'].startswith('generated:')
 assert n['no-cover']['cover']==''
 assert (t/'dist/p/sample/index.html').read_text(encoding='utf-8')==raw
 assert all(n[x['slug']]['cover']==x['cover'] for x in base)
 # Production injects exactly one beacon into each published page, preserving source files.
 assert 'cloudflareinsights.com' not in home
 build(t,analytics=True)
 token=json.loads((t/'site.json').read_text(encoding='utf-8'))['cloudflare_web_analytics_token']
 if token:
  for route in ['/', '/journal/', '/workshop/', '/copyright/', *(item['route'] for item in n.values())]:
   page=(t/'dist'/unquote(route.strip('/'))/'index.html').read_text(encoding='utf-8')
   assert page.count('data-cf-beacon=')==1 and token in page, route
  assert (w/'sample.html').read_text(encoding='utf-8')==raw
  assert token not in (t/'dist/knowledge/index.html').read_text(encoding='utf-8')
 shutil.move(w/'sample.html',j/'sample.html');build(t);n2={n['slug']:n for n in data(t)};assert n2['sample']['category']=='journal' and n2['sample']['route']==n['sample']['route'];(j/'sample.html').unlink();build(t);assert not (t/'dist/p/sample').exists()
 (w/'bad.html').write_text('<html><head><title>Bad</title></head><body><img src="missing.png"></body></html>',encoding='utf-8');build(t,False);assert (t/'dist/p/demo/index.html').exists()
 (w/'bad.html').unlink();(j/'explicit.html').write_text(raw,encoding='utf-8');build(t,False)
print(f'PASS: {len(base)} routes; home + 2 themes; links/assets; single HTML; package; GIF poster; explicit/generated/no-cover; stable artwork; move/delete; missing asset and duplicate slug validation')
