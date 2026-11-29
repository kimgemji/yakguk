(function(){
"use strict";
var DAYS=["일요일","월요일","화요일","수요일","목요일","금요일","토요일"],RE=/^(\d{1,2}):(\d{2})~(\d{1,2}):(\d{2})$/;
function kst(){var p={};new Intl.DateTimeFormat("en-US",{timeZone:"Asia/Seoul",weekday:"short",hour:"numeric",minute:"numeric",hourCycle:"h23"}).formatToParts(new Date()).forEach(function(x){p[x.type]=x.value;});
  return {wd:{Sun:0,Mon:1,Tue:2,Wed:3,Thu:4,Fri:5,Sat:6}[p.weekday],min:(+p.hour)*60+(+p.minute)};}
function span(h,day){for(var i=0;i<h.length;i++)if(h[i].day===day){var m=RE.exec(h[i].time||"");if(!m)return null;var s=+m[1]*60+(+m[2]),t=+m[3]*60+(+m[4]);if(t<=s)t+=1440;return {s:s,t:t,txt:h[i].time};}return null;}
function fmt(txt){var m=RE.exec(txt);var h2=+m[3];var e=(h2>24||(h2===24&&m[4]!=="00"))?"익일 "+("0"+(h2-24)).slice(-2)+":"+m[4]:m[3]+":"+m[4];return m[1]+":"+m[2]+"~"+e;}
function info(h){
  if(!h||!h.length)return {label:"영업시간 정보 없음",st:"na"};
  var n=kst(),today=DAYS[n.wd],y=span(h,DAYS[(n.wd+6)%7]);
  if(y&&y.t>1440&&n.min+1440<y.t){var left=y.t-(n.min+1440);return {label:"어제 영업 연장 ~"+fmt(y.txt).split("~")[1],st:left<=60?"soon":"on"};}
  var d=span(h,today);
  if(!d){var has=h.some(function(x){return x.day===today&&x.time;});return {label:"오늘("+today[0]+") 등록된 영업시간 없음",st:has?"na":"na"};}
  var lab="오늘 "+fmt(d.txt);
  if(n.min>=d.s&&n.min<d.t)return {label:lab,st:d.t-n.min<=60?"soon":"on"};
  return {label:lab,st:n.min<d.s?"before":"off"};
}
function badge(i){return {on:'<span class="b on">영업중</span>',soon:'<span class="b soon">곧 마감</span>',off:'<span class="b off">영업 종료</span>',before:'<span class="b off">영업 전</span>',na:'<span class="b na">정보 없음</span>'}[i.st]||"";}
function isOpen(i){return i.st==="on"||i.st==="soon";}
function deco(){
  document.querySelectorAll(".card[data-hours]").forEach(function(c){var i=info(JSON.parse(c.getAttribute("data-hours")||"[]"));c._open=isOpen(i);
    var st=c.querySelector(".st"),td=c.querySelector(".today");if(st)st.innerHTML=badge(i);if(td)td.textContent=i.label;});
  var s=document.querySelector(".status[data-hours]");
  if(s){var i=info(JSON.parse(s.getAttribute("data-hours")||"[]"));s.innerHTML=badge(i)+" <b>"+i.label+"</b> <small>(한국 시간 기준, 공휴일엔 공휴일 시간 적용)</small>";
    document.querySelectorAll('.hours tr[data-day="'+DAYS[kst().wd]+'"]').forEach(function(r){r.className="now";});}
}
deco();
document.querySelectorAll(".openfilter").forEach(function(cb){cb.addEventListener("change",function(){var on=cb.checked;
  var l=cb.nextElementSibling&&cb.nextElementSibling.tagName==="UL"?cb.nextElementSibling:cb.parentNode.nextElementSibling;
  if(l)l.querySelectorAll(".card").forEach(function(c){c.style.display=(on&&!c._open)?"none":"";});});});
var q=document.getElementById("q");if(!q)return;
var res=document.getElementById("res"),msg=document.getElementById("msg"),oo=document.getElementById("openonly"),D=null;
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});}
function load(cb){if(D)return cb();fetch("search.json").then(function(r){return r.json();}).then(function(j){D=j;cb();}).catch(function(){msg.textContent="목록을 불러오지 못했습니다. 지역 선택을 이용하세요.";});}
function render(){load(function(){
  var toks=q.value.trim().toLowerCase().split(/\s+/).filter(Boolean),out=D;
  if(toks.length)out=out.filter(function(d){var h=(d.n+" "+d.a+" "+d.s).toLowerCase().replace(/\s/g,"");return toks.every(function(t){return h.indexOf(t)>=0;});});
  else if(!oo.checked){res.innerHTML="";msg.textContent="";return;}
  if(oo.checked)out=out.filter(function(d){return isOpen(info(d.h));});
  msg.textContent=out.length?out.length+"곳"+(out.length>40?" 중 40곳 표시":""):"검색 결과가 없습니다. 시·군·구 이름으로 검색해 보세요.";
  res.innerHTML=out.slice(0,40).map(function(d){var i=info(d.h);return '<li class="card"><a class="name" href="p/'+esc(d.c)+'.html">'+esc(d.n)+'</a> '+badge(i)+'<div>'+esc(d.a)+'</div><div class="today">'+esc(i.label)+'</div><a class="tel" href="tel:'+esc(d.t)+'">📞 '+esc(d.t)+'</a></li>';}).join("");
});}
q.addEventListener("input",render);oo.addEventListener("change",render);
})();
