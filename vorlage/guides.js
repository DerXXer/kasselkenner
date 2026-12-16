/* Guides: Sprungleiste, Aufklappen, Momente (Handy: wischen, Laptop: Paneele), Abend, Countdown. Ohne Skript bleibt alles lesbar. */
(function(){
var D=document,alle=function(s,e){return [].slice.call((e||D).querySelectorAll(s))},breit=matchMedia('(min-width:900px)'),ruhig=matchMedia('(prefers-reduced-motion:reduce)');
var klapp=alle('.g-klapp');
function klappen(){klapp.forEach(function(d){d.open=breit.matches})}klappen();
breit.addEventListener('change',klappen);
addEventListener('beforeprint',function(){alle('main details').forEach(function(d){d.open=true})});
function oeffnen(){var z=location.hash&&D.getElementById(decodeURIComponent(location.hash.slice(1)));if(!z)return;for(var e=z;e;e=e.parentElement)if(e.tagName==='DETAILS')e.open=true;z.scrollIntoView()}
addEventListener('hashchange',oeffnen);if(location.hash)addEventListener('load',oeffnen);
var links=alle('.g-sprung a');
links.forEach(function(a){a.addEventListener('click',function(){if(a.hash===location.hash)setTimeout(oeffnen)})});
var ziele=links.map(function(a){return D.getElementById(a.hash.slice(1))});
/* Tage bis zum Start */
alle('[data-noch]').forEach(function(e){var n=Math.ceil((new Date(e.getAttribute('data-noch')+'T00:00:00')-new Date())/864e5);if(n>0){e.textContent=n===1?'Morgen geht es los':'Noch '+n+' Tage';e.hidden=false}});
/* Momente */
alle('.g-momente').forEach(function(m){
 var ul=m.querySelector('ul'),li=alle('li',ul),seg=alle('.g-segmente i',m),k=alle('.g-pfeile button',m),i=0,w=0;
 m.classList.add('lebt');
 function zeig(n){i=Math.max(0,Math.min(li.length-1,n));li.forEach(function(e,j){e.classList.toggle('an',j===i)});seg.forEach(function(e,j){e.classList.toggle('an',j<=i)});k[0].disabled=i===0;k[1].disabled=i===li.length-1}
 function hin(n){n=Math.max(0,Math.min(li.length-1,n));if(breit.matches)zeig(n);else ul.scrollTo({left:li[n].offsetLeft-li[0].offsetLeft,behavior:ruhig.matches?'auto':'smooth'})}
 k[0].onclick=function(){hin(i-1)};k[1].onclick=function(){hin(i+1)};
 ul.addEventListener('scroll',function(){if(breit.matches||w)return;w=requestAnimationFrame(function(){w=0;var ende=ul.scrollLeft+ul.clientWidth>ul.scrollWidth-4;zeig(ende?li.length-1:Math.round(ul.scrollLeft/(li[1].offsetLeft-li[0].offsetLeft)))})},{passive:true});
 ul.addEventListener('keydown',function(e){if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();hin(i+(e.key==='ArrowRight'?1:-1))}});
 li.forEach(function(e,j){
  e.addEventListener('pointerenter',function(x){if(breit.matches&&x.pointerType==='mouse')zeig(j)});
  e.addEventListener('focusin',function(){if(breit.matches)zeig(j)});
  e.addEventListener('click',function(x){if(x.target.closest('a'))return;if(breit.matches)zeig(j);else{var r=ul.getBoundingClientRect();hin(x.clientX-r.left<r.width*.3?i-1:i+1)}})});
 zeig(0);
});
/* Lesestelle in der Leiste und erreichte Uhrzeit am Abend */
var stufen=alle('.g-abend li'),t=0,aktiv=-2;alle('.g-abend').forEach(function(a){a.classList.add('lebt')});
function lesen(){t=0;var h=innerHeight,n=-1,o=stufen.map(function(e){var r=e.getBoundingClientRect();return r.top<h*.72&&r.bottom>h*.2});
 var oben=-1e9;ziele.forEach(function(z,j){if(!z)return;var y=z.getBoundingClientRect().top;if(y<190&&y>oben){oben=y;n=j}});
 stufen.forEach(function(e,j){e.classList.toggle('an',o[j])});
 if(n!==aktiv){aktiv=n;links.forEach(function(a,j){if(j===n)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current')});var a=links[n],b=a&&a.parentNode;if(b&&b.scrollWidth>b.clientWidth)b.scrollTo({left:a.offsetLeft-b.clientWidth/2+a.offsetWidth/2})}}
function gleich(){if(!t)t=requestAnimationFrame(lesen)}
addEventListener('scroll',gleich,{passive:true});addEventListener('resize',gleich);lesen();
})();
