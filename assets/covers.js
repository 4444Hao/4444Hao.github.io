'use strict';
// Only play animated thumbnails on hover or keyboard focus; touch/reduced motion stay static.
const motion=matchMedia('(prefers-reduced-motion: reduce)'), hover=matchMedia('(hover: hover)');
for(const link of document.querySelectorAll('.thumb')){const img=link.querySelector('img[data-animated]');if(!img)continue;const still=img.getAttribute('src');const play=()=>{if(!motion.matches&&hover.matches)img.src=img.dataset.animated;};const stop=()=>{img.src=still;};link.addEventListener('pointerenter',play);link.addEventListener('pointerleave',stop);const record=link.closest('.record');record.addEventListener('focusin',play);record.addEventListener('focusout',stop);motion.addEventListener('change',stop);}
