'use strict';
function initCatalogV33(){
 const list=document.querySelector('[data-catalog]');if(!list)return;
 const search=document.querySelector('#search'),tag=document.querySelector('#tag'),status=document.querySelector('#result-count'),empty=document.querySelector('#no-results'),kind=document.querySelector('#kind'),size=document.querySelector('#page-size'),nav=document.querySelector('#pagination');
 if(!search||!tag||!status||!size||!nav)return;
 const rows=[...list.querySelectorAll('.record')].map(el=>{let tags=[];try{tags=JSON.parse(el.dataset.tags||'[]')}catch{}return {el,hay:(el.dataset.search||'').toLocaleLowerCase(),tags,type:el.dataset.type||''};});
 const params=new URLSearchParams(location.search);search.value=params.get('q')||'';if([...tag.options].some(o=>o.value===params.get('tag')))tag.value=params.get('tag');if(kind&&[...kind.options].some(o=>o.value===params.get('kind')))kind.value=params.get('kind');
 let page=1;
 function render(reset=false,scroll=false){
  if(reset)page=1;
  const terms=search.value.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean),per=Number(size.value)||8;
  const matched=rows.filter(r=>terms.every(t=>r.hay.includes(t))&&(!tag.value||r.tags.includes(tag.value))&&(!kind||!kind.value||kind.value===r.type));
  const pages=Math.max(1,Math.ceil(matched.length/per));page=Math.min(pages,Math.max(1,page));const start=(page-1)*per,end=Math.min(start+per,matched.length);const visible=new Set(matched.slice(start,end).map(r=>r.el));
  for(const r of rows)r.el.hidden=!visible.has(r.el);
  status.textContent=matched.length?`显示 ${start+1}–${end} / ${matched.length} 篇（共 ${rows.length} 篇）`:`显示 0 / ${rows.length} 篇`;
  if(empty)empty.hidden=matched.length!==0;nav.hidden=pages<=1;nav.replaceChildren();
  const button=(label,target,disabled=false,active=false)=>{const b=document.createElement('button');b.type='button';b.textContent=label;b.disabled=disabled;if(active)b.setAttribute('aria-current','page');b.addEventListener('click',()=>{page=target;render(false,true);});nav.append(b);};
  if(pages>1){button('‹',page-1,page===1);for(let i=1;i<=pages;i++){if(i===1||i===pages||Math.abs(i-page)<=2)button(String(i),i,false,i===page);else if(i===2||i===pages-1){const dots=document.createElement('span');dots.textContent='…';nav.append(dots);}}button('›',page+1,page===pages);}
  if(scroll){document.querySelector('#records').scrollIntoView({block:'start'});const active=nav.querySelector('[aria-current=page]');if(active)active.focus({preventScroll:true});}
 }
 for(const el of [search,tag,kind,size])if(el)el.addEventListener(el===search?'input':'change',()=>render(true));render();
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',initCatalogV33,{once:true});else initCatalogV33();
