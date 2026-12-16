/* „Worauf hast du Lust?“ – Varianten b (Satz) und c (Karten ziehen); a braucht nur die Sortierung */
(function(){
var l=document.querySelector('.lust2');if(!l)return;
var alle=[].slice.call(l.querySelectorAll('.idee')),K=window.KKheute,art=l.getAttribute('data-art');
function rang(e){return +(e.getAttribute('data-rang')||0)}
var sort=alle.slice().sort(function(a,b){return (rang(a)>1)-(rang(b)>1)||alle.indexOf(a)-alle.indexOf(b)});
var ul=l.querySelector('.ideen');sort.forEach(function(e){ul.appendChild(e)});
if(art==='b'){
 var w=l.querySelector('[name=wer]'),m=l.querySelector('[name=lust]'),z=l.querySelector('[name=zeit]'),h=l.querySelector('.satz-hinweis'),n=l.querySelector('.satz-nacht');
 function hat(e,t){return (' '+e.getAttribute('data-tags')+' ').indexOf(' '+t+' ')>-1}
 function neu(){var p=sort.filter(function(e){return hat(e,w.value)}),g=p.filter(function(e){return hat(e,m.value)}),r=g.concat(p.filter(function(e){return g.indexOf(e)<0}));
  if(g.length)r=g.length>2?g:r;r=r.slice(0,3);sort.forEach(function(e){e.hidden=r.indexOf(e)<0});r.forEach(function(e){ul.appendChild(e)});
  h.textContent=w.value==='hund'&&m.value!=='raus'?'In die meisten Häuser darf dein Hund nicht mit. Draußen geht das:':'Dann mach das:';n.hidden=z.value!=='zwei'}
 [w,m,z].forEach(function(x){x.onchange=neu});l.classList.add('lebt');neu();
}
if(art==='c'){
 var i=0,zahl=l.querySelector('.zug-zahl');
 function zeig(){sort.forEach(function(e,k){var d=(k-i+sort.length)%sort.length;e.setAttribute('data-lage',d<3?d:'weg');e.inert=d!==0});zahl.textContent='Idee '+(i+1)+' von '+sort.length}
 function geh(s){i=(i+s+sort.length)%sort.length;zeig()}
 l.querySelector('.zug-weiter').onclick=function(){geh(1)};l.querySelector('.zug-zurueck').onclick=function(){geh(-1)};
 var x0=null;ul.addEventListener('touchstart',function(e){x0=e.touches[0].clientX},{passive:true});
 ul.addEventListener('touchend',function(e){if(x0===null)return;var dx=e.changedTouches[0].clientX-x0;x0=null;if(Math.abs(dx)>45)geh(dx<0?1:-1)},{passive:true});
 l.classList.add('lebt');zeig();
}})();
