/* Guides: Sprungleiste, Aufklappen, Momente (wischen am Handy), Auswahl, Zeitreise, Abend, Countdown. Ohne Skript bleibt alles lesbar. */
(function(){
var D=document,alle=function(s,e){return [].slice.call((e||D).querySelectorAll(s))},breit=matchMedia('(min-width:900px)'),ruhig=matchMedia('(prefers-reduced-motion:reduce)');
var klapp=alle('.g-klapp');
function klappen(){klapp.forEach(function(d){d.open=breit.matches||d.classList.contains('erst')})}klappen();
breit.addEventListener('change',klappen);
addEventListener('beforeprint',function(){alle('main details').forEach(function(d){d.open=true})});
function oeffnen(){var z=location.hash&&D.getElementById(decodeURIComponent(location.hash.slice(1)));if(!z)return;for(var e=z;e;e=e.parentElement)if(e.tagName==='DETAILS')e.open=true;z.scrollIntoView()}
addEventListener('hashchange',oeffnen);if(location.hash)addEventListener('load',oeffnen);
var links=alle('.g-sprung a');
links.forEach(function(a){a.addEventListener('click',function(){if(a.hash===location.hash)setTimeout(oeffnen)})});
var ziele=links.map(function(a){return D.getElementById(a.hash.slice(1))});
/* Tage bis zum Start */
alle('[data-noch]').forEach(function(e){var n=Math.ceil((new Date(e.getAttribute('data-noch')+'T00:00:00')-new Date())/864e5);if(n>0){e.textContent=n===1?'Morgen geht es los':'Noch '+n+' Tage';e.hidden=false}});
/* Momente: am Handy wischen oder tippen; am Laptop stehen alle offen im Raster */
alle('.g-momente').forEach(function(m){
 var ul=m.querySelector('ul'),li=alle('li',ul),seg=alle('.g-segmente i',m),i=0,w=0;
 m.classList.add('lebt');
 function tab(){if(breit.matches)ul.removeAttribute('tabindex');else ul.tabIndex=0}tab();breit.addEventListener('change',tab);
 function zeig(n){i=n;seg.forEach(function(e,j){e.classList.toggle('an',j<=i)})}
 function hin(n){n=Math.max(0,Math.min(li.length-1,n));ul.scrollTo({left:li[n].offsetLeft-li[0].offsetLeft,behavior:ruhig.matches?'auto':'smooth'})}
 ul.addEventListener('scroll',function(){if(breit.matches||w)return;w=requestAnimationFrame(function(){w=0;var ende=ul.scrollLeft+ul.clientWidth>ul.scrollWidth-4;zeig(ende?li.length-1:Math.round(ul.scrollLeft/(li[1].offsetLeft-li[0].offsetLeft)))})},{passive:true});
 ul.addEventListener('keydown',function(e){if(!breit.matches&&(e.key==='ArrowRight'||e.key==='ArrowLeft')){e.preventDefault();hin(i+(e.key==='ArrowRight'?1:-1))}});
 ul.addEventListener('click',function(x){if(breit.matches||x.target.closest('a'))return;var r=ul.getBoundingClientRect();hin(x.clientX-r.left<r.width*.3?i-1:i+1)});
 zeig(0);
});
/* Auswahl: Knopf antippen, Antwort schiebt sich herein */
alle('.g-wahl').forEach(function(s){
 var k=alle('button',s),li=alle('li',s);s.classList.add('lebt');
 function zeig(n){li.forEach(function(e,j){e.classList.toggle('war',e.classList.contains('an')&&j!==n);e.classList.toggle('an',j===n)});k.forEach(function(e,j){e.setAttribute('aria-pressed',j===n)})}
 k.forEach(function(e,j){e.addEventListener('click',function(){if(e.getAttribute('aria-pressed')!=='true')zeig(j)})});zeig(0);
});
/* Zeitreise: das Jahr auf Lesehöhe bestimmt das Bild */
var reisen=alle('.g-reise').map(function(s){s.classList.add('lebt');return{li:alle('li',s),b:alle('.g-buehne>div',s),n:-1}});
function reise(r){var n=0,h=innerHeight*.6;r.li.forEach(function(e,j){if(e.getBoundingClientRect().top<h)n=j});if(n!==r.n){r.n=n;[r.li,r.b].forEach(function(x){x.forEach(function(e,j){e.classList.toggle('an',j===n)})})}}
/* Lesestelle in der Leiste und erreichte Uhrzeit am Abend */
var stufen=alle('.g-abend li'),t=0,aktiv=-2;alle('.g-abend').forEach(function(a){a.classList.add('lebt')});
function lesen(){t=0;reisen.forEach(reise);var h=innerHeight,n=-1,o=stufen.map(function(e){var r=e.getBoundingClientRect();return r.top<h*.72&&r.bottom>h*.2});
 var oben=-1e9;ziele.forEach(function(z,j){if(!z)return;var y=z.getBoundingClientRect().top;if(y<190&&y>oben){oben=y;n=j}});
 stufen.forEach(function(e,j){e.classList.toggle('an',o[j])});
 if(n!==aktiv){aktiv=n;links.forEach(function(a,j){if(j===n)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current')});var a=links[n],b=a&&a.parentNode;if(b&&b.scrollWidth>b.clientWidth)b.scrollTo({left:a.offsetLeft-b.clientWidth/2+a.offsetWidth/2})}}
function gleich(){if(!t)t=requestAnimationFrame(lesen)}
addEventListener('scroll',gleich,{passive:true});addEventListener('resize',gleich);lesen();
})();
