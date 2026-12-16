/* Bühne „Worauf hast du Lust?“ am Laptop: Bild wechselt beim Scrollen, Überfahren und mit der Tabtaste */
(function(){
var m=document.querySelector('.momente');if(!m)return;
var l=[].slice.call(m.querySelectorAll('.idee')),q=matchMedia('(min-width:900px)'),vorher=-1;
function an(i){l.forEach(function(e,j){e.classList.toggle('an',i===j)})}
function schritt(){if(!q.matches)return;var r=m.getBoundingClientRect(),w=r.height-innerHeight,i=w<50?0:Math.max(0,Math.min(l.length-1,Math.floor(-r.top/w*l.length)));if(i!==vorher){vorher=i;an(i)}}
l.forEach(function(e,i){var a=e.querySelector('a');a.addEventListener('mousemove',function(){if(!e.classList.contains('an'))an(i)});a.addEventListener('focus',function(){an(i)})});
/* Bilder laden, kurz bevor die Bühne kommt, damit kein Wechsel leer ist */
new IntersectionObserver(function(x,o){if(x[0].isIntersecting){if(q.matches)l.forEach(function(e){e.querySelector('img').loading='eager'});o.disconnect()}},{rootMargin:'1600px'}).observe(m);
m.classList.add('lebt');schritt();addEventListener('scroll',schritt,{passive:true});addEventListener('resize',function(){vorher=-1;schritt()});
})();
/* Knopf-Variante */
(function(){
var w=document.querySelector('.wahl');if(!w)return;
var k=[].slice.call(w.querySelectorAll('.wahl-knoepfe button')),f=[].slice.call(w.querySelectorAll('.wahl-feld'));
function an(i){k.forEach(function(b,j){b.setAttribute('aria-pressed',i===j)});f.forEach(function(x,j){x.hidden=i!==j})}
/* nach dem ersten Tippen die übrigen Bilder holen, damit der nächste Wechsel sofort steht */
function holen(){f.forEach(function(x){[].forEach.call(x.querySelectorAll('img'),function(b){b.loading='eager'})});holen=function(){}}
k.forEach(function(b,i){b.onclick=function(){an(i);holen()}});w.classList.add('lebt');an(0);
})();
