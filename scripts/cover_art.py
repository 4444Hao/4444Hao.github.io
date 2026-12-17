"""Deterministic grayscale cover illustrations, not scientific diagrams.
No network, no extra dependencies, no writes to content or source assets.
"""
import hashlib, math, random, re
from pathlib import Path

FAMILIES=('graphite','ascii','pixel','geometry','science','recursive')
SUBJECTS=(('bio',('生物电子','神经电','bioelectronics','bioe')),('semiconductor',('半导体','能带','semiconductor')),('flex',('柔性电子','柔性电路','flexible electronics','flex')),('instrument',('仪器分析','光谱','spectroscopy','instrument')),('polymer',('高分子','聚合物','polymer')),('geometry',('数学','线性代数','几何','概率','mathematics')),('ascii',('ascii','终端','字符','terminal')),('pixel',('像素','pixel')),('recursive',('递归','recursive')),('science',('科研','仿真','分子动力学','vacnt','lammps','research')),('ascii',('计算机','编程','python','llm','obsidian','ai')))

def subject(entry):
    # Match meaningful title, slug and tags, not menus or full body.
    text=' '.join([entry['title'],entry['slug'],*entry['tags']]).casefold()
    for key,words in SUBJECTS:
        for word in words:
            if (word in text if any(ord(c)>127 for c in word) else re.search(r'(?<![a-z0-9])'+re.escape(word)+r'(?![a-z0-9])',text)):
                return key
    return None

def art(seed, family=None):
    rng=random.Random(int(hashlib.sha256(seed.encode()).hexdigest(),16)); family=family or rng.choice(FAMILIES)
    w,h=480,260; s=[]
    def line(x,y,X,Y,c='#454545',width=1,opacity=1):s.append(f'<path d="M{x:.1f} {y:.1f}L{X:.1f} {Y:.1f}" fill="none" stroke="{c}" stroke-width="{width}" opacity="{opacity}"/>')
    def path(points,c='#393939',width=1.5,fill='none',close=False,opacity=1):
        d='M'+'L'.join(f'{x:.1f} {y:.1f}' for x,y in points)+('Z' if close else '')
        s.append(f'<path d="{d}" stroke="{c}" stroke-width="{width}" fill="{fill}" opacity="{opacity}" stroke-linejoin="round" stroke-linecap="round"/>')
    def circle(x,y,r,fill='none',c='#444',width=1.2):s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}" stroke="{c}" stroke-width="{width}"/>')
    def rect(x,y,W,H,fill,c='none',width=1):s.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{W:.1f}" height="{H:.1f}" fill="{fill}" stroke="{c}" stroke-width="{width}"/>')
    def curve(f,a=0,b=1,n=140,**kw):path([f(a+(b-a)*i/n) for i in range(n+1)],**kw)
    rect(0,0,w,h,'#e9e7e2');s.append('<rect width="480" height="260" fill="url(#grain)" opacity=".45"/>')
    for x,y in [(17,17),(463,17),(17,243),(463,243)]:line(x-6,y,x+6,y,'#888');line(x,y-6,x,y+6,'#888')
    phase=rng.uniform(0,6.28)
    if family=='bio':
        # branching neural forms with contact pads
        for x,y in [(100,130),(245,78),(360,168)]:
            for j in range(8):
                a=j*math.tau/8+phase; L=rng.randint(34,60); ex=x+math.cos(a)*L;ey=y+math.sin(a)*L
                path([(x,y),(x+(ex-x)*.52+rng.uniform(-6,6),y+(ey-y)*.52),(ex,ey)],width=1.4)
                for k in (-.5,.5):line(ex,ey,ex+20*math.cos(a+k),ey+20*math.sin(a+k),width=.9)
            circle(x,y,17,'#b5b2ac',width=2);circle(x+3,y-2,6,'#454545')
        path([(115,130),(180,123),(230,83),(300,108),(344,165)],width=2)
        for j in range(5):rect(395,40+j*32,30,14,'#c9c5bd','#555');line(425,47+j*32,455,47+j*32)
    elif family=='semiconductor':
        for j in range(5):
            for i in range(7):
                x=38+i*34+(j%2)*17;y=48+j*36+3*math.sin(i*.8+phase)
                if i<6:line(x,y,x+34,y,'#888',.8)
                if j<4:line(x,y,x+(-17 if j%2 else 17),y+36,'#777',.8)
                circle(x,y,4+rng.random()*2,'#393939' if (i+j)%2 else '#bcb8b1')
        line(290,218,452,218);line(290,218,290,34)
        for off in (0,17):
            curve(lambda t:(300+140*t,66+(40+phase*4)*(t-.5)**2+off),width=2)
            curve(lambda t:(300+140*t,172-(40+phase*4)*(t-.5)**2+off),width=2)
        for i in range(7):line(294+i*23,131,305+i*23,131,'#999',1)
        circle(366,83,4,'#333')
    elif family=='flex':
        for j in range(9):curve(lambda t:(35+410*t,65+j*14+40*math.sin(2*math.pi*t+phase*.2)),width=1.2,c='#555')
        for j in range(4):curve(lambda t:(42+390*t,62+j*35+40*math.sin(math.tau*t+phase*.2)),width=2.2,c='#222')
        for i in range(9):
            x=50+i*45;y=62+40*math.sin(math.tau*(x-35)/410+phase*.2)
            rect(x,y+35,12,14,'#4b4b4b','#222');circle(x+6,y+42,2,'#dedbd3')
    elif family=='instrument':
        for x,r in [(106,24+rng.randint(0,10)),(189,16+rng.randint(0,9)),(261,28+rng.randint(0,12))]:
            circle(x,116,r,'#c9c5bd','#424242',2);circle(x,116,r*.72,'#e7e5df');line(x,116-r,x,116+r,'#777')
        rect(37,96,28,40,'#aaa','#333');line(65,116,300,116,'#333',1.5)
        path([(285,145),(322,70),(356,145)],width=2,fill='#c5c1ba',close=True)
        for i in range(6):line(330,116,442,54+i*(25+phase),'#555',1.1)
        for j in range(4):curve(lambda t:(49+212*t,214-j*5-32*math.exp(-((t-.23-j*.13)/.07)**2)),width=1,c='#555')
    elif family=='polymer':
        for j in range(5):
            pts=[(25+i*26,48+j*39+12*math.sin(i*.73+phase+j*1.2)+rng.uniform(-4,4)) for i in range(17)]
            path(pts,width=2.4,c='#555')
            for i,(x,y) in enumerate(pts):
                circle(x,y,4.5,'#424242' if i%3==0 else '#d0ccc5')
                if i%4==2:line(x,y,x+8,y-17,'#555');circle(x+8,y-17,3,'#a29f99')
    elif family=='ascii':
        # shaded rotating torus rendered as actual monospace glyphs
        chars=' .:-=+*#%@'; grid={}; A=phase; B=.7
        for i in range(110):
            u=i*math.tau/110
            for j in range(65):
                v=j*math.tau/65;x=(1.7+.75*math.cos(v))*math.cos(u);y=(1.7+.75*math.cos(v))*math.sin(u);z=.75*math.sin(v)
                Y=y*math.cos(B)-z*math.sin(B);Z=y*math.sin(B)+z*math.cos(B);X=x*math.cos(A)-Y*math.sin(A);Y=x*math.sin(A)+Y*math.cos(A)
                gx=round(24+X*8);gy=round(9+Y*3.3); lum=max(0,min(9,int(4+3*math.cos(v)+2*math.sin(u))))
                if (gx,gy) not in grid or grid[gx,gy][0]<Z:grid[gx,gy]=(Z,chars[lum])
        rect(27,30,426,200,'#242424')
        for (x,y),(z,ch) in grid.items():
            if 0<=x<49 and 0<=y<19:s.append(f'<text x="{45+x*8}" y="{48+y*10}" font-family="monospace" font-size="12" fill="#e6e3db">{ch}</text>')
    elif family=='pixel':
        palette=['#272727','#505050','#777','#a7a7a4','#c9c7c1','#e6e3dd']; step=6
        rect(30,32,420,198,palette[0]);
        for yy in range(33):
            for xx in range(70):
                ridge=15+5*math.sin(xx*.12+phase)+3*math.sin(xx*.33+phase)
                ridge2=23+3*math.sin(xx*.2+phase)
                if yy>ridge:col=palette[2 if yy<ridge2 else 1]
                elif (xx-49)**2+(yy-8)**2<23:col=palette[5]
                elif rng.random()<.035:col=palette[4]
                else:continue
                rect(30+xx*step,32+yy*step,step,step,col)
        for x in range(30,450,6):
            if rng.random()<.45:rect(x,218,6,12,'#171717')
    elif family=='geometry':
        for j in range(15):
            t=j/14;curve(lambda u:(240+(165-75*t)*math.cos(u+phase+t),130+(100-40*t)*math.sin(u)),0,math.tau,100,width=.9,c='#444',opacity=.85)
        for j in range(14):
            a=j*math.tau/14;line(240,130,240+192*math.cos(a),130+107*math.sin(a),'#888',.6)
        circle(240,130,7,'#222')
    elif family=='recursive':
        for j in range(21):
            scale=.89**j; a=j*.11+phase*.09; pts=[]
            for x,y in [(-185,-98),(185,-98),(185,98),(-185,98)]:pts.append((240+scale*(x*math.cos(a)-y*math.sin(a)),130+scale*(x*math.sin(a)+y*math.cos(a))))
            path(pts,close=True,width=1.6 if j%4==0 else .8,c='#333' if j%2 else '#777')
        circle(240,130,3,'#222')
    elif family=='science':
        for j in range(8):curve(lambda t:(34+410*t,130+(j-3.5)*20+18*math.sin(t*math.tau*(1+j*.18)+phase)*math.sin(t*math.pi)),width=1.15,c='#444')
        for j in range(10):line(35+j*45,35,35+j*45,225,'#999',.6,.6)
    else: # graphite: layered pencil ridge contours and hatching
        for j in range(6):
            pts=[(x,83+j*22+20*math.sin(x*.013+phase+j*.7)+10*math.sin(x*.036+j)) for x in range(26,456,5)]
            path(pts+[(455,230),(26,230)],c='#777',width=.8,fill=['#dad7d0','#c8c5bf','#b9b7b1','#a9a7a2','#96948e','#7c7a75'][j],close=True)
        for j in range(400):
            x=rng.uniform(28,451); y=rng.uniform(135,228);line(x,y,x+rng.uniform(2,9),y-rng.uniform(4,12),'#434343',.55,.36)
        circle(355,59,22,'#efede7','#555',.9)
    return '<svg xmlns="http://www.w3.org/2000/svg" width="480" height="260" viewBox="0 0 480 260"><defs><pattern id="grain" width="9" height="11" patternUnits="userSpaceOnUse"><circle cx="1" cy="2" r=".45" fill="#a29f99"/><circle cx="6" cy="8" r=".35" fill="#817e79"/></pattern></defs>'+''.join(s)+'</svg>'

def generated_cover(out,entry):
    key=hashlib.sha256(('cover-v36|'+entry['slug']).encode()).hexdigest()
    family=subject(entry) or FAMILIES[int(key[:8],16)%len(FAMILIES)]
    rel=Path('assets/generated/covers')/(key+'.svg'); dest=out/rel;dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(art(key,family),encoding='utf-8')
    return '/'+rel.as_posix(),'', 'generated:'+family
