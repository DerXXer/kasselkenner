/* „Worauf hast du Lust?“: Knopf antippen, passende Erlebnisse zeigen */
(function(){
var w=document.querySelector('.wahl');if(!w)return;
var k=[].slice.call(w.querySelectorAll('.wahl-knoepfe button')),f=[].slice.call(w.querySelectorAll('.wahl-feld'));
function an(i){k.forEach(function(b,j){b.setAttribute('aria-pressed',i===j)});f.forEach(function(x,j){x.hidden=i!==j})}
/* nach dem ersten Tippen die übrigen Bilder holen, damit der nächste Wechsel sofort steht */
function holen(){f.forEach(function(x){[].forEach.call(x.querySelectorAll('img'),function(b){b.loading='eager'})});holen=function(){}}
k.forEach(function(b,i){b.onclick=function(){w.classList.add('getippt');an(i);holen()}});w.classList.add('lebt');an(0);
})();
/* Termine: das Foto wechselt mit der Zeile; Ratgeber: am Laptop alles offen, am Handy zum Aufklappen */
(function(){
var d=document.querySelector('.demnaechst');
if(d){var b=[].slice.call(d.querySelectorAll('.fotos img'));
[].forEach.call(d.querySelectorAll('li[data-foto]'),function(l){function an(){b.forEach(function(x){if(x.getAttribute('data-foto')===l.getAttribute('data-foto')){x.loading='eager';x.classList.add('an')}else x.classList.remove('an')})}
l.addEventListener('mouseenter',an);l.addEventListener('focusin',an)})}
var r=[].slice.call(document.querySelectorAll('.register details')),q=matchMedia('(min-width:761px)');
function stellen(){r.forEach(function(x){x.open=q.matches;x.firstElementChild.tabIndex=q.matches?-1:0})}
r.forEach(function(x){x.firstElementChild.addEventListener('click',function(e){if(q.matches)e.preventDefault()})});
if(r.length){stellen();q.addEventListener('change',stellen)}
})();
