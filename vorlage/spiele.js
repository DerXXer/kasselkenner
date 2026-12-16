/* Interaktive Bausteine der Guides. Ohne Skript stehen alle Inhalte offen da; nichts wird nach außen gesendet. */
(function(){
var D=document,alle=function(s,e){return [].slice.call((e||D).querySelectorAll(s))},ein=function(s,e){return (e||D).querySelector(s)},
 breit=matchMedia('(min-width:900px)'),ruhig=matchMedia('(prefers-reduced-motion:reduce)');
function zeig(e,an){if(e)e.hidden=!an}
function grenz(x,a,b){return Math.max(a,Math.min(b,x))}
function euro(x){x=Math.round(x*100)/100;return x===0?'0 Euro':(x%1?x.toFixed(2).replace('.',','):x)+' Euro'}
function wechsel(f){if(D.startViewTransition&&!ruhig.matches){var v=D.startViewTransition(f),n=function(){};v.ready.catch(n);v.finished.catch(n)}else f()}
function druck(b,i){b.forEach(function(e,j){e.setAttribute('aria-pressed',j===i)})}
/* Knopfreihe und Plus/Minus: f bekommt Nummer oder Zahl, beim Zähler gibt sie den Text zurück */
function reihe(k,f){var b=alle('button',k);zeig(k,1);b.forEach(function(e,i){e.addEventListener('click',function(){druck(b,i);f(i)})});b.forEach(function(e,i){if(e.getAttribute('aria-pressed')==='true')f(i)})}
function zaehl(c,a,z,s,f,x){var b=alle('button',c),o=ein('output',c);function g(n){x=grenz(n,a,z);o.textContent=f(x);b[0].disabled=x<=a;b[1].disabled=x>=z}zeig(c,1);b[0].addEventListener('click',function(){g(x-s)});b[1].addEventListener('click',function(){g(x+s)});g(x===undefined?+c.getAttribute('data-s'):x);return g}
var MON=['Januar','Februar','März','April','Mai','Juni','Juli','August','September','Oktober','November','Dezember'];
/* waagerecht ziehen, senkrecht bleibt Scrollen */
function ziehen(e,f,ende){var x0=0,y0=0,an=0;e.addEventListener('pointerdown',function(x){if(x.button||x.target.closest('a,button'))return;an=1;x0=x.clientX;y0=x.clientY;try{e.setPointerCapture(x.pointerId)}catch(_){}f(x,0,0,'an')});
 e.addEventListener('pointermove',function(x){if(an)f(x,x.clientX-x0,x.clientY-y0,'zug')});
 ['pointerup','pointercancel'].forEach(function(n){e.addEventListener(n,function(x){if(!an)return;an=0;if(ende)ende(x,x.clientX-x0,x.clientY-y0,n==='pointercancel')})})}
/* Scrollen: alle Bausteine teilen sich eine Messung je Bild */
var laeufer=[],t=0;function lauf(){t=0;laeufer.forEach(function(f){f()})}function gleich(){if(!t)t=requestAnimationFrame(lauf)}
addEventListener('scroll',gleich,{passive:true});addEventListener('resize',gleich);addEventListener('load',gleich);
var bau={
finder:function(s){var b=alle('.f-leiste button',s),li=alle('.f-liste>li',s),z=ein('.f-zahl',s),h=alle('input',s),name='kk-'+location.pathname.replace(/\//g,''),an=[],nur=li.every(function(x){return x.getAttribute('data-f').indexOf(',')<0});zeig(ein('.f-leiste',s),1);
 li.forEach(function(x,j){x.style.viewTransitionName='f'+j});
 function zahl(){var n=li.filter(function(x){return !x.hidden}).length;var g=h.filter(function(x){return x.checked}).length;z.textContent=h.length?(an.length?n+' Werke hier, ':'')+g+' von '+h.length+' gefunden':an.length?(n===1?'1 Treffer':n?n+' Treffer':'Beides zusammen gibt es nicht. Nimm einen Filter weg.'):li.length+' Vorschläge';s.style.setProperty('--f',h.length?g/h.length*100+'%':'0%')}
 function filtern(){li.forEach(function(x){var f=x.getAttribute('data-f').split(',');x.hidden=!an.every(function(a){return f.indexOf(a)>=0})});zahl()}
 b.forEach(function(k){k.addEventListener('click',function(){var a=k.getAttribute('aria-pressed')!=='true',w=k.textContent;if(nur){b.forEach(function(y){y.setAttribute('aria-pressed','false')});an=[]}k.setAttribute('aria-pressed',a);an=a?an.concat(w):an.filter(function(y){return y!==w});wechsel(filtern)})});
 if(h.length){var m=[];try{m=JSON.parse(localStorage.getItem(name)||'[]')}catch(_){}h.forEach(function(x){x.checked=m.indexOf(x.value)>=0;x.addEventListener('change',function(){try{localStorage.setItem(name,JSON.stringify(h.filter(function(y){return y.checked}).map(function(y){return y.value})))}catch(_){}zahl()})})}
 zahl()},
preis:function(s){var li=alle('.p-leute li',s),p=li.map(function(x){return +x.getAttribute('data-p')}),n=li.map(function(x){return +ein('.p-zahl',x).getAttribute('data-n')}),
 pk=alle('.p-pakete li',s).map(function(x){return{e:x,n:x.firstChild.textContent,p:+x.getAttribute('data-p'),d:x.getAttribute('data-d').split(',').map(function(y){return y.split(':').map(Number)})}}),su=ein('.p-summe',s),w=ein('.p-weg',s);zeig(su,1);zeig(w,1);
 function best(c,tief,merk){var k=c.join();if(merk[k])return merk[k];var r={p:c.reduce(function(a,x,i){return a+x*p[i]},0),u:[]};if(tief<12)pk.forEach(function(q){if(q.d.length>1&&!n[q.d[0][0]])return;var d=c.slice(),nutzt=0;q.d.forEach(function(y){if(d[y[0]]){nutzt=1;d[y[0]]=Math.max(0,d[y[0]]-y[1])}});if(!nutzt)return;var x=best(d,tief+1,merk);if(x.p+q.p<r.p-.001)r={p:x.p+q.p,u:[q].concat(x.u)}});return merk[k]=r}
 function rechnen(){var r=best(n,0,{}),einzeln=n.reduce(function(a,x,i){return a+x*p[i]},0),z={};r.u.forEach(function(q){z[q.n]=(z[q.n]||0)+1});su.textContent=euro(r.p);pk.forEach(function(q){q.e.classList.toggle('an',r.u.indexOf(q)>=0)});
  var t=Object.keys(z).map(function(k){return z[k]>1?z[k]+' Mal '+k:k}).join(' und ');w.textContent=!n.some(Boolean)?'Wer kommt mit? Tipp auf das Plus.':r.u.length?'Am günstigsten mit: '+t+'. Einzeln wären es '+euro(einzeln)+'.':'Einzelkarten sind hier am günstigsten.';
  li.forEach(function(x,i){ein('output',x).textContent=n[i];alle('button',x)[0].disabled=!n[i];alle('button',x)[1].disabled=n[i]>=12})}
 li.forEach(function(x,i){var b=alle('button',x);zeig(b[0],1);zeig(b[1],1);zeig(ein('output',x),1);b[0].addEventListener('click',function(){n[i]=Math.max(0,n[i]-1);rechnen()});b[1].addEventListener('click',function(){n[i]=Math.min(12,n[i]+1);rechnen()})});rechnen()},
ring:function(s){var g=alle('g',s),li=alle('.r-tafel li',s),m=ein('.r-mitte',s),i=0,k=alle('.s-weiter button',s);zeig(ein('.r-rad',s),1);zeig(ein('.s-weiter',s),1);
 function f(n){i=(n+li.length)%li.length;g.forEach(function(e,j){e.classList.toggle('an',j===i);e.classList.toggle('vor',j<i)});li.forEach(function(e,j){e.classList.toggle('an',j===i)});ein('b',m).textContent=i+1;ein('span',m).textContent=ein('.r-eck b',li[i]).textContent}
 g.forEach(function(e,j){e.addEventListener('click',function(){f(j)});e.addEventListener('pointerenter',function(x){if(x.pointerType==='mouse'&&x.buttons)f(j)})});
 /* am Handy mit dem Daumen im Kreis fahren */
 var rad=ein('svg',s);ziehen(rad,function(x,dx,dy,w){if(w==='an')return;var e=D.elementFromPoint(x.clientX,x.clientY);e=e&&e.closest('g');if(e&&g.indexOf(e)>=0&&g.indexOf(e)!==i)f(g.indexOf(e))},function(x,dx,dy){if(Math.abs(dx)+Math.abs(dy)<8){var e=D.elementFromPoint(x.clientX,x.clientY);e=e&&e.closest('g');if(e)f(g.indexOf(e))}});
 k[0].addEventListener('click',function(){f(i-1)});k[1].addEventListener('click',function(){f(i+1)});ziehen(ein('ol',s),function(){},function(x,dx,dy,ab){if(!ab&&Math.abs(dx)>50)f(i+(dx<0?1:-1))});f(0)},
panorama:function(s){var f=ein('.n-fenster',s),li=alle('li',s),ta=ein('.n-tafel',s),b=li.map(function(e){return ein('button',e)});zeig(ta,1);
 function hin(i,still){li.forEach(function(e,j){e.classList.toggle('an',j===i)});b.forEach(function(e,j){e.setAttribute('aria-expanded',j===i)});ta.innerHTML=ein('.n-txt',li[i]).innerHTML;if(!breit.matches&&!still)f.scrollTo({left:li[i].offsetLeft-f.clientWidth/2,behavior:ruhig.matches?'auto':'smooth'})}
 b.forEach(function(e,i){zeig(e,1);e.addEventListener('click',function(){hin(i)});e.addEventListener('pointerenter',function(x){if(x.pointerType==='mouse')hin(i,1)})});
 function mitte(){if(!breit.matches)f.scrollLeft=Math.max(0,li[0].offsetLeft-f.clientWidth/2)}hin(0,1);mitte();addEventListener('load',mitte)},
plan:function(s){var u=ein('.l-tage',s),li=alle('.l-tage>li',s),b=alle('.l-reiter button',s),w=0;zeig(ein('.l-reiter',s),1);b.forEach(function(e,i){e.addEventListener('click',function(){druck(b,i);u.scrollTo({left:li[i].offsetLeft-li[0].offsetLeft,behavior:ruhig.matches?'auto':'smooth'})})});
 u.addEventListener('scroll',function(){if(w)return;w=requestAnimationFrame(function(){w=0;druck(b,Math.round(u.scrollLeft/(li[1].offsetLeft-li[0].offsetLeft)))})},{passive:true})},
sterne:function(s){var c=ein('canvas',s),x=c.getContext('2d'),b=ein('.h-licht',s),k=ein('.h-kuppel',s),W,H,tp=0,dr=-.6,v=0,hell=0,ziel=0,ti=0,sicht=0;zeig(b,1);k.addEventListener('pointermove',function(e){if(e.buttons)s.classList.add('gezogen')});
 /* Rektaszension in Stunden, Deklination in Grad, Helligkeit: echte Lage rund um den Polarstern */
 var st={a:[11.06,61.75,1.8],b:[11.03,56.38,2.3],c:[11.9,53.69,2.4],d:[12.26,57.03,3.3],e:[12.9,55.96,1.8],f:[13.4,54.93,2.2],g:[13.79,49.31,1.9],p:[2.53,89.26,2],q:[17.54,86.59,4.3],r:[16.77,82.04,4.2],t:[15.73,77.79,4.3],u:[14.85,74.16,2.1],v:[15.35,71.83,3],w:[16.29,75.76,4.9],A:[.15,59.15,2.3],B:[.68,56.54,2.2],C:[.95,60.72,2.4],D:[1.43,60.24,2.7],E:[1.91,63.67,3.4]},
 bilder=[['Großer Wagen','abcdefg','da'],['Kleiner Wagen','pqrtuvw','wt'],['Kassiopeia','ABCDE','']],rest=[],sa=7;
 function zuf(){sa=(sa*16807)%2147483647;return sa/2147483647}for(var i=0;i<900;i++){rest.push([zuf()*6.283,Math.sqrt(zuf())*1.5,Math.pow(zuf(),5)*1.7+.35,zuf()*6.28])}
 function mass(){var q=k.getBoundingClientRect(),d=Math.min(2,devicePixelRatio||1);W=q.width;H=q.height;c.width=W*d;c.height=H*d;x.setTransform(d,0,0,d,0,0)}
 function ort(p){var fr=74,R=Math.min(W*.62,(H-fr)*.5)/45,a=-p[0]*Math.PI/12+dr,r=(90-p[1])*R;return[W/2+Math.sin(a)*r,(H-fr)*.5-Math.cos(a)*r]}
 function mal(n){ti=0;hell+=(ziel-hell)*.05;if(Math.abs(ziel-hell)<.002)hell=ziel;v*=.95;if(!ruhig.matches)dr+=.00022+v;x.clearRect(0,0,W,H);var gr=Math.max(W,H)*.75;
  rest.forEach(function(p){var a=p[0]+dr,r=p[1]*gr,f=hell*(ruhig.matches?1:.72+.28*Math.sin(n/700+p[3]));x.globalAlpha=f*grenz(p[2],.3,1);x.fillStyle=p[2]>1.4?'#FFE9A8':'#fff';x.beginPath();x.arc(W/2+Math.sin(a)*r,H/2-Math.cos(a)*r,p[2],0,7);x.fill()});
  bilder.forEach(function(g){var q=g[1].split('').map(function(m){return ort(st[m])});x.globalAlpha=hell*.5;x.strokeStyle='#FFE9A8';x.lineWidth=1.2;x.beginPath();q.forEach(function(p,i){i?x.lineTo(p[0],p[1]):x.moveTo(p[0],p[1])});if(g[2]){var A=ort(st[g[2][0]]),Z=ort(st[g[2][1]]);x.moveTo(A[0],A[1]);x.lineTo(Z[0],Z[1])}x.stroke();x.globalAlpha=hell;x.fillStyle='#fff';g[1].split('').forEach(function(m,i){x.beginPath();x.arc(q[i][0],q[i][1],4.4-st[m][2]*.6,0,7);x.fill()});
   var mx=q.reduce(function(a,p){return a+p[0]},0)/q.length,my=Math.max.apply(0,q.map(function(p){return p[1]}));x.globalAlpha=hell*.9;x.font='600 15px "Instrument Sans",sans-serif';x.textAlign='center';x.fillStyle='#FFE9A8';x.fillText(g[0],mx,my+26)});
  x.globalAlpha=1;if(sicht&&(!ruhig.matches||hell!==ziel))ti=requestAnimationFrame(mal)}
 function los(){if(!ti)ti=requestAnimationFrame(mal)}mass();addEventListener('resize',function(){mass();los()});
 b.addEventListener('click',function(){ziel=ziel?0:1;s.classList.toggle('dunkel',!!ziel);b.textContent=ziel?'Licht an':'Licht aus';b.setAttribute('aria-pressed',!!ziel);zeig(ein('.h-tipp',s),!!ziel);s.classList.remove('gezogen');clearTimeout(tp);if(ziel)tp=setTimeout(function(){s.classList.add('gezogen')},5000);los()});
 var l=0;ziehen(k,function(e,dx,dy,w){if(w==='an'){l=e.clientX;return}v=(e.clientX-l)*.0007;dr+=(e.clientX-l)*.003;l=e.clientX;los()});
 new IntersectionObserver(function(q){sicht=q[0].isIntersecting;if(sicht)los()}).observe(k)},
linie:function(s){var b=alle('.m-wahl button',s),li=alle('.m-wege>li',s);zeig(ein('.m-wahl',s),1);function f(i){druck(b,i);li.forEach(function(e,j){e.classList.toggle('an',j===i)})}b.forEach(function(e,i){e.addEventListener('click',function(){f(i)})});f(0)},
ampel:function(s){var b=alle('.a-wahl button',s),li=alle('ul>li',s);zeig(ein('.a-wahl',s),1);function f(i){druck(b,i);li.forEach(function(e,j){e.classList.toggle('an',j===i)})}b.forEach(function(e,i){e.addEventListener('click',function(){f(i)});e.addEventListener('pointerenter',function(x){if(x.pointerType==='mouse'&&breit.matches)f(i)})});f(0)},
test:function(s){var f=alle('fieldset',s),li=alle('.x-erg>li',s),n=ein('.x-neu',s),sch=ein('.x-schritt',s),fr=ein('.x-fragen',s),i=0,pk={};zeig(fr,1);
 function setz(fokus){f.forEach(function(e,j){zeig(e,j===i)});zeig(fr,i<f.length);zeig(n,i>=f.length);sch.textContent='Frage '+(i+1)+' von '+f.length;s.style.setProperty('--s',i/f.length);var b=-1,wer=-1;li.forEach(function(e,j){e.classList.remove('an');var p=pk[e.getAttribute('data-k')]||0;if(p>b){b=p;wer=j}});if(i>=f.length){li[wer].classList.add('an');var h=ein('h3',li[wer]);h.tabIndex=-1;h.focus({preventScroll:true})}else if(fokus){sch.tabIndex=-1;sch.focus({preventScroll:true})}}
 f.forEach(function(e){alle('button',e).forEach(function(b){b.addEventListener('click',function(){b.getAttribute('data-k').split('+').forEach(function(k){k=k.trim();pk[k]=(pk[k]||0)+1+(f.length-i)*.01});i++;wechsel(function(){setz(1)})})})});n.addEventListener('click',function(){i=0;pk={};wechsel(function(){setz(1)})});setz()},
pfad:function(s){var w=ein('.b-werk',s),sv=ein('svg',s),p=alle('path',sv),k=ein('circle',sv),li=alle('ol>li',s),L=0,da=[],an=-1;
 function bau(){var q=w.getBoundingClientRect();sv.setAttribute('viewBox','0 0 '+q.width+' '+q.height);var pt=li.map(function(e){var r=ein('.b-punkt',e).getBoundingClientRect();return[r.left-q.left+r.width/2,r.top-q.top+r.height/2]}),d='M'+pt[0],rodel=s.classList.contains('rodel');
  for(var i=1;i<pt.length;i++){var a=pt[i-1],b=pt[i],h=b[1]-a[1],x=(i%2?1:-1)*(breit.matches?90:rodel?22:14);d+='C'+[a[0]+x,a[1]+h*.4,b[0]+x,b[1]-h*.4,b[0],b[1]].join(' ')}
  p.forEach(function(e){e.setAttribute('d',d)});L=p[1].getTotalLength();p[1].style.strokeDasharray=L;da=pt;f()}
 function f(){if(!L)return;var q=w.getBoundingClientRect(),y=innerHeight*.58-q.top,a=0,b=L;if(y<=da[0][1])b=0;else if(y>=da[da.length-1][1])a=L;else for(var i=0;i<16;i++){var m=(a+b)/2;if(p[1].getPointAtLength(m).y<y)a=m;else b=m}var l=y>=da[da.length-1][1]?L:b,o=p[1].getPointAtLength(l);p[1].style.strokeDashoffset=L-l;k.setAttribute('cx',o.x);k.setAttribute('cy',o.y);li.forEach(function(e,j){e.classList.toggle('an',da[j][1]<=y+2)})}
 bau();laeufer.push(f);addEventListener('load',bau);if('ResizeObserver'in window)new ResizeObserver(bau).observe(w)},
lampe:function(s){var r=ein('.c-raum',s),b=ein('button',s),an=0,von=0;zeig(b,1);function setz(x,y){r.style.setProperty('--x',x+'%');r.style.setProperty('--y',y+'%')}
 function maus(e){von=1;var q=r.getBoundingClientRect();setz((e.clientX-q.left)/q.width*100,(e.clientY-q.top)/q.height*100)}
 r.addEventListener('pointermove',function(e){if(e.pointerType==='mouse')maus(e)});ziehen(r,maus);b.addEventListener('click',function(){an=!an;s.classList.toggle('hell',an);b.textContent=an?'Licht aus':'Licht an';b.setAttribute('aria-pressed',an)});setz(50,55);
 if(!ruhig.matches){var si=0;new IntersectionObserver(function(q){si=q[0].isIntersecting;if(si&&!von)requestAnimationFrame(h)}).observe(r);var h=function(n){if(von||!si)return;setz(50+Math.sin(n/1500)*28,52+Math.cos(n/1100)*14);requestAnimationFrame(h)}}},
gang:function(s){var l=ein('.j-lauf',s),bi=ein('img',s),z=ein('.j-zahl',s),n=ein('b',z),li=alle('li',s),ziel=+s.getAttribute('data-z'),v=li.map(function(e){return +e.getAttribute('data-v')});zeig(z,1);
 laeufer.push(function(){var m=innerHeight*.62,c=li.map(function(e){var r=e.getBoundingClientRect();return r.top+r.height/2}),x=0,j=-1;if(m>=c[c.length-1])x=ziel;else for(var i=0;i<c.length-1;i++)if(m>=c[i]&&m<c[i+1])x=v[i]+(m-c[i])/(c[i+1]-c[i])*(v[i+1]-v[i]);c.forEach(function(y,i){if(y<m+80)j=i});n.textContent=Math.round(x);if(!ruhig.matches)bi.style.transform='scale('+(1+x/ziel*.28)+')';li.forEach(function(e,i){e.classList.toggle('an',i===j)})})},
tarif:function(s){var tr=alle('tbody tr',s),g=alle('.t-schalter',s),st=ein('.t-stufen',s),b=ein('.t-preis b',s),u=ein('.t-preis span',s),i=0;zeig(ein('.t-werk',s),1);
 function f(){var k=g.map(function(x){return ein('[aria-pressed=true]',x).textContent}).join('+'),z=tr.filter(function(x){return !g.length||x.getAttribute('data-k')===k})[0],c=z.cells[i+1].textContent;b.textContent=c;b.style.setProperty('--g',c.length);u.textContent=alle('button',st)[i].textContent+(g.length?', '+k.replace(/\+/g,', '):'')}
 g.forEach(function(x){reihe(x,f)});reihe(st,function(j){i=j;f()})},
dauer:function(s){var ol=ein('ol',s),li=alle('li',ol),erst=1;
 reihe(ein('.s-knoepfe',s),function(i){var p=li.map(function(e){var x=e.getAttribute('data-p').split(';')[i];return x===''||x==='?'?null:+x}),o=li.map(function(e,j){return j}).sort(function(a,b){return (p[a]===null?1e9:p[a])-(p[b]===null?1e9:p[b])}),alt=li.map(function(e){return e.offsetTop});
  o.forEach(function(j,k){var e=li[j];ol.appendChild(e);e.classList.toggle('aus',p[j]===null);e.classList.toggle('best',!k);ein('b',e).textContent=p[j]===null?(e.getAttribute('data-p').split(';')[i]==='?'?'Preis vor Ort':'Geht hier nicht'):euro(p[j])});
  if(!erst&&!ruhig.matches)li.forEach(function(e,j){var d=alt[j]-e.offsetTop;if(d)e.animate([{transform:'translateY('+d+'px)'},{transform:'none'}],{duration:380,easing:'cubic-bezier(.2,.75,.2,1)'})});erst=0})},
offen:function(s){var li=alle('.o-was li',s),tag=ein('.o-tag',s),art=s.getAttribute('data-art'),b=li.map(function(e){return e.getAttribute('data-b').split(';').map(function(y){return y.split(',').map(Number)})});
 function da(j,x){return b[j].some(function(y){return x>=y[0]&&x<=y[1]})}
 if(art!=='Tag'){var g=art==='Jahre'?ein('[data-g]',s).getAttribute('data-g').split(';').map(Number):null,k=ein('.s-knoepfe',s),st=0;
  if(!g)alle('button',k).forEach(function(e,j){if(j===new Date().getMonth())st=j;e.setAttribute('aria-pressed','false')});if(!g)alle('button',k)[st].setAttribute('aria-pressed','true');
  return reihe(k,function(i){var x=g?g[i]:i+1,ul=li[0].parentNode;li.forEach(function(e,j){e.classList.toggle('weg',!da(j,x))});li.slice().sort(function(p,q){return (p.classList.contains('weg')?1:0)-(q.classList.contains('weg')?1:0)||li.indexOf(p)-li.indexOf(q)}).forEach(function(e){ul.appendChild(e)})})}
 var k=ein('.o-kal',s),t=ein('.o-tage',k),pf=alle('.o-monat button',k),a=+k.getAttribute('data-a'),z=+k.getAttribute('data-z'),x=+k.getAttribute('data-s');zeig(k,1);zeig(tag,1);
 function d(n){return new Date((n-719163)*864e5)}function n(j,m,t){return Date.UTC(j,m,t)/864e5+719163}
 function mal(){var q=d(x),j=q.getUTCFullYear(),m=q.getUTCMonth(),e=n(j,m,1),l=n(j,m+1,0),h='';ein('.o-monat b',k).textContent=MON[m];pf[0].disabled=e<=a;pf[1].disabled=l>=z;
  ['Mo','Di','Mi','Do','Fr','Sa','So'].forEach(function(w){h+='<span aria-hidden="true">'+w+'</span>'});for(var i=(d(e).getUTCDay()+6)%7;i;i--)h+='<i></i>';
  for(i=e;i<=l;i++){var hat=li.some(function(o,j){return o.hasAttribute('data-m')&&da(j,i)});h+='<button type="button" data-x="'+i+'"'+(hat?' class="hat"':'')+(i<a||i>z?' disabled':'')+' aria-pressed="'+(i===x)+'" aria-label="'+(i-e+1)+'. '+MON[m]+(hat?', mit Programm':'')+'">'+(i-e+1)+'</button>'}
  t.innerHTML=h;var c=0;li.forEach(function(o,j){var an=da(j,x);o.hidden=!an;c+=an});
  var w=(x-e+1)+'. '+MON[m];if(!c){var v=-1,bei=1e9;b.forEach(function(r,j){r.forEach(function(y){if(y[0]>x&&y[0]<bei){bei=y[0];v=j}})});if(v>=0){li[v].hidden=false;w+=': noch nichts los. Als Nächstes kommt'}else w+=': das Jahr ist geschafft'}tag.textContent=w}
 t.addEventListener('click',function(e){var q=e.target.closest('button');if(!q)return;x=+q.getAttribute('data-x');mal();ein('[data-x="'+x+'"]',t).focus({preventScroll:true})});
 t.addEventListener('keydown',function(e){var w={ArrowLeft:-1,ArrowRight:1,ArrowUp:-7,ArrowDown:7}[e.key];if(!w)return;e.preventDefault();x=grenz(x+w,a,z);mal();ein('[data-x="'+x+'"]',t).focus({preventScroll:true})});
 function blatt(w){var q=d(x),j=q.getUTCFullYear(),m=q.getUTCMonth()+w;x=grenz(n(j,m,1),a,z);var l=n(j,m+1,0),i=x;while(i<=Math.min(l,z)&&!li.some(function(o,r){return o.hasAttribute('data-m')&&da(r,i)}))i++;if(i<=Math.min(l,z))x=i;mal()}
 pf[0].addEventListener('click',function(){blatt(-1)});pf[1].addEventListener('click',function(){blatt(1)});mal()},
woche:function(s){var ul=ein('.o-was ul',s),li=alle('li',ul),z=ein('.o-tag',s),tag=(new Date().getDay()+6)%7,x=10,k=ein('.w-tage',s);zeig(z,1);
 function f(){var n=0,p=0;li.forEach(function(e){var an=e.getAttribute('data-w').split('|')[tag].split(';').some(function(y){if(!y)return false;y=y.split(',');return x>=+y[0]&&x<+y[1]});e.classList.toggle('weg',!an);if(an){n++;p+=+e.getAttribute('data-n')}});li.slice().sort(function(a,b){return (a.classList.contains('weg')?1:0)-(b.classList.contains('weg')?1:0)||li.indexOf(a)-li.indexOf(b)}).forEach(function(e){ul.appendChild(e)});z.textContent=n+' von '+li.length+' offen, zusammen '+p+' Plätze'}
 druck(alle('button',k),tag);zaehl(ein('.s-zaehler',s),0,23,1,function(v){x=v;f();return v+' Uhr'});reihe(k,function(i){tag=i;f()})},
gruppe:function(s){var li=alle('ul>li',s),k=ein('.u-koepfe',s),kn=ein('.s-knoepfe',s),b=alle('button',kn);
 var setz=zaehl(ein('.s-zaehler',s),2,60,1,function(n){var g=Math.ceil(n/15),h='';for(var a=0;a<g;a++){h+='<span>';for(var i=0;i<Math.min(15,n-a*15);i++)h+='<i></i>';h+='</span>'}k.innerHTML=h;b.forEach(function(e){e.setAttribute('aria-pressed',+e.textContent===n)});
  li.forEach(function(e){var f=e.getAttribute('data-f'),b=ein('b',e);b.textContent=f==='fuehrung'?euro(g*180)+' für '+(g===1?'eine Führung':g+' Führungen'):f==='eigene'?euro(g<3?g*45:90+(g-2)*22.5):euro(n*(n>=11?26.1:29))});return n+' Personen'},24);
 zeig(kn,1);b.forEach(function(e){e.addEventListener('click',function(){setz(+e.textContent)})})},
umkreis:function(s){var w=ein('.y-werk',s),g=w.getAttribute('data-g').split(';').map(Number),li=alle('li',w),z=ein('.y-zahl',s);zeig(z,1);reihe(ein('.s-knoepfe',s),function(i){var n=0;li.forEach(function(e){var an=i>=g.length||+e.getAttribute('data-m')<=g[i];e.hidden=!an;n+=an});z.textContent=n+' Ziele, das nächste zuerst'})},
uhr:function(s){var li=alle('ol>li',s),n=ein('.z-naechst',s),c=ein('.s-zaehler',s);zeig(n,1);
 function noch(h){var m=Math.round(h*60),st=Math.floor(m/60);return !m?'Geht gerade los':'In '+(st?st+(st===1?' Stunde':' Stunden')+(m%60?' ':''):'')+(m%60?m%60+' Minuten':'')}
 zaehl(c,+c.getAttribute('data-a'),+c.getAttribute('data-z'),.5,function(x){var d=0;li.forEach(function(e){var u=+e.getAttribute('data-u');e.hidden=u<x||!d;if(u>=x&&!d){d=1;n.innerHTML='<span>'+noch(u-x)+'</span><h3>'+ein('h3',e).innerHTML+'</h3><p>'+ein('.s-rechts',e).textContent+'. '+ein('p',e).innerHTML+'</p>'}});return Math.floor(x)+(x%1?'.30':'')+' Uhr'})}
};
/* Titel mit zwei Fotos: ziehen oder Wort antippen */
alle('.g-titel.doppel').forEach(function(s){var b=alle('.t2-wahl button',s),an=0;s.classList.add('lebt');zeig(ein('.t2-wahl',s),1);
 function setz(x){x=grenz(x,0,100);s.style.setProperty('--x',x+'%');druck(b,x<50?1:0)}
 b.forEach(function(e,i){e.addEventListener('click',function(){an=1;s.classList.add('gleitet');setz(i?0:100)})});
 ziehen(s,function(e,dx,dy,w){if(w==='an')return;if(!an&&Math.abs(dx)<6)return;an=1;s.classList.remove('gleitet');var q=s.getBoundingClientRect();setz((e.clientX-q.left)/q.width*100)});
 setz(100);if(ruhig.matches)setz(62);else setTimeout(function(){if(an)return;s.classList.add('gleitet');setz(breit.matches?62:56)},900)});
alle('.g-spiel').forEach(function(s){var a=/ s-(\w+)/.exec(' '+s.className)[1];if(bau[a]){s.classList.add('lebt');try{bau[a](s)}catch(e){s.classList.remove('lebt');setTimeout(function(){throw e})}}});
gleich();
})();
