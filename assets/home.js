'use strict';
const scene=document.querySelector('.scene');
for(const link of document.querySelectorAll('.door'))link.addEventListener('click',e=>{if(e.button!==0||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey||matchMedia('(prefers-reduced-motion: reduce)').matches)return;e.preventDefault();scene.classList.add('leaving');setTimeout(()=>location.assign(link.href),170);});
addEventListener('pageshow',()=>scene.classList.remove('leaving'));
