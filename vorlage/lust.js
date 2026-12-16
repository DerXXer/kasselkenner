/* „Worauf hast du Lust?“: Knopf antippen, passende Erlebnisse zeigen */
(function(){
var w=document.querySelector('.wahl');if(!w)return;
var k=[].slice.call(w.querySelectorAll('.wahl-knoepfe button')),f=[].slice.call(w.querySelectorAll('.wahl-feld'));
function an(i){k.forEach(function(b,j){b.setAttribute('aria-pressed',i===j)});f.forEach(function(x,j){x.hidden=i!==j})}
/* nach dem ersten Tippen die übrigen Bilder holen, damit der nächste Wechsel sofort steht */
function holen(){f.forEach(function(x){[].forEach.call(x.querySelectorAll('img'),function(b){b.loading='eager'})});holen=function(){}}
k.forEach(function(b,i){b.onclick=function(){w.classList.add('getippt');an(i);holen()}});w.classList.add('lebt');an(0);
})();
