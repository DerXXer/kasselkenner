/* „Heute in Kassel“: rechnet Öffnungszeiten für heute (Zeitzone Kassel) und blendet Vergangenes aus.
   Zeiten nur aus dem Faktenspeicher: BP-054, BP-069, BP-040, BP-004, BP-218, KS-246, KS-315, KS-331, KS-342, KS-436, KS-595.
   Ergebnis je Ort und Tag: [auf, zu] in Minuten, null = zu, 'frag' = Feiertag ohne belegte Uhrzeit. */
(function(){
function T(j,m,t){return new Date(Date.UTC(j,m-1,t))}
function plus(d,n){return new Date(d.getTime()+n*864e5)}
function md(d){return (d.getUTCMonth()+1)*100+d.getUTCDate()}
function ostern(j){var a=j%19,b=Math.floor(j/100),c=j%100,d=Math.floor(b/4),e=b%4,f=Math.floor((b+8)/25),g=Math.floor((b-f+1)/3),h=(19*a+b-d-g+15)%30,i=Math.floor(c/4),k=c%4,l=(32+2*e+2*i-h-k)%7,m=Math.floor((a+11*h+22*l)/451),n=h+l-7*m+114;return T(j,Math.floor(n/31),n%31+1)}
function ab(d){return Math.round((d-ostern(d.getUTCFullYear()))/864e5)}
function feier(d){return [101,501,1003,1225,1226].indexOf(md(d))>-1||[-2,1,39,50,60].indexOf(ab(d))>-1}
function wt(d){return d.getUTCDay()}
function nterFr(d,l){return wt(d)===5&&l.indexOf(Math.ceil(d.getUTCDate()/7))>-1}
var h=60,zuHeritage=[1224,1225,1231];
function heritage(d,tage,auf,zu){var m=md(d);if(zuHeritage.indexOf(m)>-1)return null;if(m===101)return [12*h,zu];return tage.indexOf(wt(d))>-1||feier(d)?[auf,zu]:null}
var DiSo=[0,2,3,4,5,6];
var wasser=window.KK_WASSER||[];
var ZEIT={
 markt:function(d){var j=d.getUTCFullYear(),m=md(d);if(j===2026)return (m>=1123&&m<=1223)||(m>=1227&&m<=1230)?[11*h,20*h]:null;if(j===2027&&((m>=1122&&m<=1223)||(m>=1227&&m<=1230)))return 'frag';return null},
 wasser:function(d){return wasser.indexOf(d.toISOString().slice(0,10))>-1?[14.5*h,16*h]:null},
 schloss:function(d){return heritage(d,DiSo,10*h,nterFr(d,[1,3])?19*h:17*h)},
 landes:function(d){return heritage(d,DiSo,10*h,nterFr(d,[2])?19*h:17*h)},
 planetarium:function(d){return heritage(d,[0,4,5,6],10*h,17*h)},
 burg:function(d){var m=md(d),s=m>=401&&m<=1031;return heritage(d,s?DiSo:[0,5,6],10*h,s?17*h:16*h)},
 herkules:function(d){var m=md(d);return m>=401&&m<=1031&&(wt(d)!==1||feier(d))?[10*h,17*h]:null},
 gewaechs:function(d){var m=md(d);if(m>=401&&m<=1031)return null;if([1224,1225,1231,101].indexOf(m)>-1)return 'frag';return wt(d)!==1||feier(d)?[10*h,17*h]:null},
 grimm:function(d){var m=md(d);if(m===1224||m===101)return null;if(m===1231)return [10*h,14*h];if(m===1225||m===1226||ab(d)===1||ab(d)===50)return [10*h,18*h];return wt(d)===1?(feier(d)?'frag':null):[10*h,18*h]},
 natur:function(d){var m=md(d);if(m===1224||m===1231)return null;if(feier(d))return 'frag';return {0:[10*h,18*h],2:[10*h,17*h],3:[10*h,20*h],4:[10*h,17*h],5:[10*h,17*h],6:[10*h,17*h]}[wt(d)]||null},
 therme:function(d){var m=md(d);if(m===1224)return null;if(m===1231)return [9*h,16*h];if(m===101)return [12*h,22*h];return [9*h,22*h]}
};
function uhr(m){var s=Math.floor(m/60),r=m%60;return s+(r?'.'+(r<10?'0':'')+r:'')+' Uhr'}
var WT=['So','Mo','Di','Mi','Do','Fr','Sa'],WTL=['Sonntag','Montag','Dienstag','Mittwoch','Donnerstag','Freitag','Samstag'],MO=['Januar','Februar','März','April','Mai','Juni','Juli','August','September','Oktober','November','Dezember'];
function naechster(k,d){for(var i=1;i<=340;i++){var e=plus(d,i),z=ZEIT[k](e);if(z){var w=i===1?'morgen':i<7?WT[wt(e)]:e.getUTCDate()+'. '+MO[e.getUTCMonth()];return z==='frag'?w:w+' ab '+uhr(z[0])}}return ''}
/* Rang: 0 jetzt offen, 1 öffnet heute noch, 2 Feiertag fraglich, 3 zu */
function lage(k,d,min){var z=ZEIT[k](d);if(z==='frag')return {r:2,t:'heute Sonderzeiten, kurz prüfen'};
 if(z&&min>=z[0]&&min<z[1])return {r:0,t:'offen bis '+uhr(z[1])};
 if(z&&min<z[0])return {r:1,t:'heute ab '+uhr(z[0])};
 var n=naechster(k,d);return {r:3,t:n?'wieder '+n:'derzeit zu'}}
function jetzt(){var p={};new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Berlin',year:'numeric',month:'numeric',day:'numeric',hour:'numeric',minute:'numeric',hourCycle:'h23'}).formatToParts(new Date()).forEach(function(x){p[x.type]=+x.value});return {d:T(p.year,p.month,p.day),min:p.hour*60+p.minute}}
function malen(n){
 [].forEach.call(document.querySelectorAll('[data-lust]'),function(e){var l=lage(e.getAttribute('data-lust'),n.d,n.min);e.className='live r'+l.r;var t=l.t.replace(/^wieder /,'');e.textContent=t.charAt(0).toUpperCase()+t.slice(1);e.hidden=false;e.closest('.idee').setAttribute('data-rang',l.r)});
 [].forEach.call(document.querySelectorAll('[data-jetzt]'),function(e){var o=e.getAttribute('data-jetzt'),l=lage(o,n.d,n.min),zu=o==='wasser'?'Gerade Pause':o==='herkules'?'Plattform gerade zu':'Gerade zu';e.className='jetzt r'+l.r;e.textContent=l.r===0?'Jetzt '+l.t:l.r===3?(l.t==='derzeit zu'?zu:zu+', '+l.t):l.t.charAt(0).toUpperCase()+l.t.slice(1);e.hidden=false});
 var tafel=document.querySelector('.heute');if(!tafel)return;
 tafel.querySelector('.heute-tag').textContent=WTL[wt(n.d)]+', '+n.d.getUTCDate()+'. '+MO[n.d.getUTCMonth()];
 var ul=tafel.querySelector('ul'),li=[].slice.call(ul.children);
 li.forEach(function(e,i){var l=lage(e.getAttribute('data-ort'),n.d,n.min);e._r=l.r;if(e._i===undefined)e._i=i;e.className='r'+l.r;e.querySelector('.wann').textContent=l.t;
  /* Saisonales nur zeigen, wenn es in den nächsten zwei Wochen läuft */
  var s=e.hasAttribute('data-saison'),da=!s;for(var t=0;s&&t<14;t++)if(ZEIT[e.getAttribute('data-ort')](plus(n.d,t)))da=true;e.hidden=!da});
 li.sort(function(a,b){return a._r-b._r||a._i-b._i}).forEach(function(e){ul.appendChild(e)});
 tafel.classList.add('lebt');
 var iso=n.d.toISOString().slice(0,10),frei=0;
 [].forEach.call(document.querySelectorAll('[data-bis]'),function(e){e.hidden=e.getAttribute('data-bis')<iso});
 [].forEach.call(document.querySelectorAll('.demnaechst li'),function(e){if(e.hidden)return;if(++frei>5){e.hidden=true;return}
  var v=e.getAttribute('data-von'),q=Math.round((new Date(v+'T00:00:00Z')-n.d)/864e5);e.querySelector('.noch').textContent=q<=0?'läuft gerade':q===1?'morgen':'in '+q+' Tagen'});
}
window.KKheute={lage:lage,T:T,malen:malen};
malen(jetzt());setInterval(function(){malen(jetzt())},60000);
var mehr=document.querySelector('.heute-mehr');if(mehr)mehr.onclick=function(){var a=document.querySelector('.heute').classList.toggle('alles');mehr.setAttribute('aria-expanded',a);mehr.textContent=a?'Weniger anzeigen':'Alle Ziele anzeigen'};
var k=[].slice.call(document.querySelectorAll('.lust-wahl button')),f=[].slice.call(document.querySelectorAll('.lust-feld'));
function w(i){k.forEach(function(b,j){b.setAttribute('aria-pressed',i===j)});f.forEach(function(x,j){x.hidden=i!==j})}
k.forEach(function(b,i){b.onclick=function(){w(i)}});if(k.length){document.querySelector('.lust').classList.add('lebt');w(0)}
})();
