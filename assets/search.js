'use strict';
document.addEventListener('DOMContentLoaded', () => {
  const list=document.querySelector('[data-catalog]'); if(!list)return;
  const search=document.querySelector('#search'), tag=document.querySelector('#tag'), status=document.querySelector('#result-count'), empty=document.querySelector('#no-results');
  if(!search||!tag||!status)return;
  const records=[...list.querySelectorAll('.record')], params=new URLSearchParams(location.search);
  search.value=params.get('q')||'';
  const selected=params.get('tag')||''; if([...tag.options].some(o=>o.value===selected))tag.value=selected;
  function apply(){const terms=search.value.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);let count=0;for(const item of records){const hay=item.dataset.search.toLocaleLowerCase();const tags=JSON.parse(item.dataset.tags);const ok=terms.every(t=>hay.includes(t))&&(!tag.value||tags.includes(tag.value));item.hidden=!ok;if(ok)count++;} status.textContent=`显示 ${count} / ${records.length} 篇`;if(empty)empty.hidden=count!==0||records.length===0;}
  search.addEventListener('input',apply);tag.addEventListener('change',apply);apply();
});
