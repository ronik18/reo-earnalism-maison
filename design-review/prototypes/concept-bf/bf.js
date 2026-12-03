(function(){
function $(s,r){return (r||document).querySelector(s)}function $$(s,r){return [].slice.call((r||document).querySelectorAll(s))}
var rd=$('#reader');
if(rd){var fs=1.25,theme='paper',bar=$('.rbar'),last=0;
function setfs(v){fs=Math.max(1.05,Math.min(1.7,v));document.body.style.setProperty('--fs',fs+'rem');$('#fsv').textContent=Math.round(fs/1.25*100)+'%'}
$('#smaller').onclick=function(){setfs(fs-.1)};$('#larger').onclick=function(){setfs(fs+.1)};
$$('[data-theme]').forEach(function(b){b.onclick=function(){document.body.dataset.theme=b.dataset.theme;$$('[data-theme]').forEach(function(x){x.setAttribute('aria-pressed',x==b)})}});
var ctl=$('.ctl'),aa=$('#aa');aa.onclick=function(){var o=ctl.classList.toggle('open');aa.setAttribute('aria-expanded',o)};
document.addEventListener('keydown',function(e){if(e.key=='Escape'&&ctl.classList.contains('open')){ctl.classList.remove('open');aa.setAttribute('aria-expanded',false);aa.focus()}});
addEventListener('scroll',function(){var y=scrollY,h=document.documentElement.scrollHeight-innerHeight;$('.prog i').style.width=(h>0?y/h*100:0)+'%';
if(!ctl.classList.contains('open')&&!bar.contains(document.activeElement))bar.classList.toggle('hide',y>last&&y>240);last=y},{passive:true});}
/* clock formatting */
function fmt(s){s=Math.max(0,Math.round(s));return Math.floor(s/60)+':'+('0'+s%60).slice(-2)}
/* listener */
var wv=$('#wave');
if(wv){var D=2300,pos=612,sp=1,play=false,speeds=[.8,1,1.25,1.5,2],si=1,sleeps=[0,15,30],sl=0,N=96,iv;
var seed=7;function rnd(){seed=(seed*9301+49297)%233280;return seed/233280}
for(var i=0;i<N;i++){var h=18+Math.round(Math.abs(Math.sin(i/6.2))*46+rnd()*30);wv.insertAdjacentHTML('beforeend','<i style="height:'+h+'%"></i>')}
var bars=$$('i',wv),chs=$$('#chap li'),starts=[0,540,1180,1760];
function paint(){var n=Math.round(pos/D*N);bars.forEach(function(b,i){b.classList.toggle('on',i<n)});
$('#cur').textContent=fmt(pos);$('#rem').textContent='−'+fmt(D-pos);wv.setAttribute('aria-valuenow',Math.round(pos));wv.setAttribute('aria-valuetext',fmt(pos)+' of '+fmt(D));
var c=0;starts.forEach(function(s,i){if(pos>=s)c=i});chs.forEach(function(li,i){if(i==c)li.setAttribute('aria-current','true');else li.removeAttribute('aria-current')});
$('#resume').textContent='Reader and video resume at '+fmt(pos)}
function icon(p){return p?'<svg width="34" height="34" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="6" y="5" width="4.2" height="14" rx="1"/><rect x="13.8" y="5" width="4.2" height="14" rx="1"/></svg>':'<svg width="34" height="34" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5.2v13.6a1 1 0 0 0 1.5.86l11-6.8a1 1 0 0 0 0-1.72l-11-6.8A1 1 0 0 0 8 5.2z"/></svg>'}
function toggle(){play=!play;$('#play').innerHTML=icon(play);$('#play').setAttribute('aria-label',play?'Pause':'Play');clearInterval(iv);if(play)iv=setInterval(function(){pos=Math.min(D,pos+.25*speeds[si]);if(pos>=D){toggle()}paint()},250)}
$('#play').onclick=toggle;$('#back').onclick=function(){pos=Math.max(0,pos-15);paint()};$('#fwd').onclick=function(){pos=Math.min(D,pos+15);paint()};
$('#speed').onclick=function(){si=(si+1)%speeds.length;this.textContent=speeds[si]+'×';this.setAttribute('aria-label','Playback speed '+speeds[si]+' times')};
$('#sleep').onclick=function(){sl=(sl+1)%sleeps.length;this.textContent=sleeps[sl]?'Sleep in '+sleeps[sl]+' min':'Sleep timer';this.setAttribute('aria-pressed',sl>0)};
wv.onclick=function(e){var r=wv.getBoundingClientRect();pos=Math.max(0,Math.min(D,(e.clientX-r.left)/r.width*D));paint()};
wv.onkeydown=function(e){if(e.key=='ArrowRight'){pos=Math.min(D,pos+15);paint();e.preventDefault()}if(e.key=='ArrowLeft'){pos=Math.max(0,pos-15);paint();e.preventDefault()}};
chs.forEach(function(li,i){$('button',li).onclick=function(){pos=starts[i];paint()}});
paint()}
/* video */
var sc=$('#scrub');
if(sc){var VD=760,vp=214,vplay=false,cc=true,vs=[1,1.25,1.5],vi=0,viv;
var LINES=[[0,"Every afternoon, as they were coming from school, the children used to go and play in the Giant's garden."],[60,"It was a large lovely garden, with soft green grass."],[130,"Here and there over the grass stood beautiful flowers like stars."],[210,"“How happy we are here!” they cried to each other."],[300,"One day the Giant came back."],[390,"“What are you doing here?” he cried in a very gruff voice, and the children ran away."],[520,"“My own garden is my own garden,” said the Giant."],[640,"So he built a high wall all round it."]];
var sc_=$$('#scenes li'),sst=[0,130,300,520];
function vpaint(){var pc=vp/VD*100;$('i',sc).style.width=pc+'%';$('b',sc).style.left=pc+'%';$('#vcur').textContent=fmt(vp);$('#vdur').textContent=fmt(VD);
var t='';LINES.forEach(function(l){if(vp>=l[0])t=l[1]});var c=$('#cc');c.textContent=t;c.hidden=!cc;
sc.setAttribute('aria-valuenow',Math.round(vp));sc.setAttribute('aria-valuetext',fmt(vp)+' of '+fmt(VD));
var k=0;sst.forEach(function(s,i){if(vp>=s)k=i});sc_.forEach(function(li,i){if(i==k)li.setAttribute('aria-current','true');else li.removeAttribute('aria-current')});}
function vtoggle(){vplay=!vplay;$('#bigplay').hidden=vplay;$('#vplay').innerHTML=vplay?'<svg width="26" height="26" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="6" y="5" width="4.2" height="14" rx="1"/><rect x="13.8" y="5" width="4.2" height="14" rx="1"/></svg>':'<svg width="26" height="26" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5.2v13.6a1 1 0 0 0 1.5.86l11-6.8a1 1 0 0 0 0-1.72l-11-6.8A1 1 0 0 0 8 5.2z"/></svg>';$('#vplay').setAttribute('aria-label',vplay?'Pause':'Play');clearInterval(viv);if(vplay)viv=setInterval(function(){vp=Math.min(VD,vp+.25*vs[vi]);if(vp>=VD)vtoggle();vpaint()},250)}
$('#vplay').onclick=vtoggle;$('#bigplay').onclick=vtoggle;
$('#cctog').onclick=function(){cc=!cc;this.setAttribute('aria-pressed',cc);vpaint()};
$('#vspeed').onclick=function(){vi=(vi+1)%vs.length;this.textContent=vs[vi]+'×'};
sc.onclick=function(e){var r=sc.getBoundingClientRect();vp=Math.max(0,Math.min(VD,(e.clientX-r.left)/r.width*VD));vpaint()};
sc.onkeydown=function(e){if(e.key=='ArrowRight'){vp=Math.min(VD,vp+10);vpaint();e.preventDefault()}if(e.key=='ArrowLeft'){vp=Math.max(0,vp-10);vpaint();e.preventDefault()}};
sc_.forEach(function(li,i){$('button',li).onclick=function(){vp=sst[i];vpaint()}});
vpaint()}
})();
