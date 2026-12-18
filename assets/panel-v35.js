'use strict';
// Decorations only. The catalog remains accessible without this script.
(()=>{
 if(document.body.dataset.section!=='journal')return;
 const layout=document.querySelector('.catalog-layout'), side=layout?.querySelector('.side'), main=layout?.querySelector('.catalog-main'), banner=document.querySelector('.category-banner:not(.no-art)');
 if(!layout||!side||!main)return;
 const mq=matchMedia('(min-width:1101px)'), frames=[...side.children,main,...(banner?[banner]:[])];
 const ns='http://www.w3.org/2000/svg';
 function svg(cls){const s=document.createElementNS(ns,'svg');s.setAttribute('class',cls);s.setAttribute('aria-hidden','true');s.setAttribute('focusable','false');return s;}
 function path(s,d,fill,stroke,width,opacity=1){const p=document.createElementNS(ns,'path');for(const [k,v] of Object.entries({d,fill,stroke,'stroke-width':width,'stroke-linejoin':'round','stroke-linecap':'round',opacity}))p.setAttribute(k,v);s.append(p);}
 // Deterministic minor ink wobble; never changes the actual layout or hit areas.
 function ink(points,seed,amp){let d=`M${points[0][0]},${points[0][1]}`;for(let i=0;i<points.length;i++){const a=points[i],b=points[(i+1)%points.length],dx=b[0]-a[0],dy=b[1]-a[1],len=Math.hypot(dx,dy),n=Math.max(1,Math.ceil(len/20));for(let j=1;j<=n;j++){const t=j/n,w=j===n?0:Math.sin((i+1)*31+j*5.93+seed)*amp;d+=`L${(a[0]+dx*t-dy/len*w).toFixed(2)},${(a[1]+dy*t+dx/len*w).toFixed(2)}`;}}return d+'Z';}
 const state=new Map();
 function mount(el){if(state.has(el))return state.get(el);const bg=svg('panel-shape'),fg=svg('panel-stroke');el.prepend(bg);el.append(fg);el.classList.add('v35-framed');const item={bg,fg};state.set(el,item);return item;}
 function clear(){
  layout.style.removeProperty('--seam-rise');
  layout.style.removeProperty('--index-rise');
  for(const [el,{bg,fg}] of state){
   bg.remove();fg.remove();el.classList.remove('v35-framed');
   el.querySelector(':scope > img')?.style.removeProperty('clip-path');
  }
  state.clear();
 }
 // The banner and the two panels below it share one page-wide cut.
 // Measure the drop from the right edge, including the slanted column divider.
 const inset=2, dividerTop=34, dividerBottom=-10;
 const slope=banner?Math.tan(1.8*Math.PI/180):0;
 function draw(){
  if(!mq.matches){clear();return;}
  frames.forEach(mount);
  const bounds=layout.getBoundingClientRect();
  if(!bounds.width)return;
  const dropAt=x=>(bounds.right-inset-x)*slope;
  const rise=dropAt(bounds.left+inset);
  const indexRise=dropAt(main.getBoundingClientRect().left+dividerTop+inset);
  layout.style.setProperty('--seam-rise',rise+'px');
  layout.style.setProperty('--index-rise',indexRise+'px');

  // Use the final height after reserving space for both horizontal headings.
  const root=layout.getBoundingClientRect();
  const divider=y=>dividerTop+(dividerBottom-dividerTop)*Math.max(0,Math.min(1,(y-root.top)/Math.max(root.height,1)));
  frames.forEach((el,i)=>{
   const r=el.getBoundingClientRect(),w=r.width,h=r.height;
   if(w<1||h<1)return;
   const {bg,fg}=state.get(el);
   const a=divider(r.top),b=divider(r.bottom);
   const l=inset,t=inset,right=w-inset,bottom=h-inset;
   let pts;
   if(el===banner){
    pts=[[l,t],[right,t],[right,bottom-rise],[l,bottom]];
   }else if(el===main){
    pts=[[l+a,t+indexRise],[right,t],[right,bottom],[l+b,bottom]];
   }else{
    const first=el===side.firstElementChild;
    const drop=first?dropAt(r.left+right+a):0;
    pts=[[l,t+(first?rise:0)],[right+a,t+drop],[right+b,bottom],[l,bottom]];
   }
   for(const s of [bg,fg]){s.setAttribute('viewBox',`0 0 ${w} ${h}`);s.replaceChildren();}
   const clean='M'+pts.map(p=>p.join(',')).join('L')+'Z';
   path(bg,clean,'#fff','none',0);
   path(fg,ink(pts,i*17,0.8),'none','#101010',2.6);
   const inner=pts.map(([x,y],j)=>[x+(j===0||j===3?2:-2),y+(j<2?2:-2)]);
   path(fg,ink(inner,i*19+1,0.85),'none','#222',0.8,.65);
   // Both illustrations clip to the exact vertices used for the ink.
   const image=el.querySelector(':scope > img');
   if(image)image.style.clipPath='polygon('+pts.map(([x,y])=>`${x}px ${y}px`).join(', ')+')';
  });
 }
 let queued=false;function schedule(){if(queued)return;queued=true;requestAnimationFrame(()=>{queued=false;draw();});}
 const obs=new ResizeObserver(schedule);obs.observe(layout);frames.forEach(el=>obs.observe(el));mq.addEventListener('change',schedule);window.addEventListener('load',schedule,{once:true});schedule();
})();
