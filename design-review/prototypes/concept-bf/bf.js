(function(){
var B=window.BOOKS||[],EXTRA={0:['r','l','w'],4:['r','w'],10:['r','l']};
function cset(n){n=('0'+n).slice(-2);var b='../shared/covers-opt/c'+n+'-';return b+'160.webp 160w, '+b+'240.webp 240w, '+b+'320.webp 320w'}
function $(s,r){return (r||document).querySelector(s)}function $$(s,r){return [].slice.call((r||document).querySelectorAll(s))}
var NAMES={r:'Read',l:'Listen',w:'Watch'};
function card(b){var m=EXTRA[b.id]||['r'];
return '<a class="bk" href="reader.html"><span class="cv"><img src="../shared/covers-opt/c'+('0'+b.id).slice(-2)+'-240.webp" srcset="'+cset(b.id)+'" sizes="(max-width:760px) 45vw,220px" width="240" height="360" loading="lazy" alt=""><span class="pips" aria-hidden="true">'+m.map(function(k){return '<i class="'+k+'"></i>'}).join('')+'</span></span><b class="'+(b.lang=='bn'?'bn':'')+'" lang="'+b.lang+'">'+b.title+'</b><small>'+b.author+'<span class="sr" style="position:absolute;left:-999px"> Available to '+m.map(function(k){return NAMES[k].toLowerCase()}).join(', ')+'</span></small></a>'}
/* library */
var g=$('#grid');
if(g){var st={q:'',fmt:'all',lang:'all',author:'all',sort:'featured'};
var authors=[];B.forEach(function(b){if(authors.indexOf(b.author)<0)authors.push(b.author)});
$('#author').innerHTML='<option value="all">All authors</option>'+authors.map(function(a){return '<option>'+a+'</option>'}).join('');
function match(b){var m=EXTRA[b.id]||['r'];
if(st.q&&(b.title+' '+b.author).toLowerCase().indexOf(st.q.toLowerCase())<0)return false;
if(st.fmt!='all'&&m.indexOf(st.fmt)<0)return false;if(st.lang!='all'&&b.lang!=st.lang)return false;
if(st.author!='all'&&b.author!=st.author)return false;return true}
function render(){var r=B.filter(match);
if(st.sort=='title')r.sort(function(a,b){return a.title.localeCompare(b.title,a.lang=='bn'&&b.lang=='bn'?'bn':'en')});
if(st.sort=='author')r.sort(function(a,b){return a.author.localeCompare(b.author,'en')||a.id-b.id});
g.innerHTML=r.length?r.map(card).join(''):'<div class="empty"><h2>No titles match</h2><p>Try a shorter search, or clear a filter.</p><button class="btn" id="clr2" type="button">Clear all filters</button></div>';
$('#count').textContent=r.length+(r.length==1?' title':' titles');
var ch=[];if(st.q)ch.push(['q','Search: '+st.q]);if(st.fmt!='all')ch.push(['fmt',NAMES[st.fmt]]);if(st.lang!='all')ch.push(['lang',st.lang=='bn'?'বাংলা':'English']);if(st.author!='all')ch.push(['author',st.author]);
$('#chips').innerHTML=ch.map(function(c){return '<button class="chip" data-k="'+c[0]+'" type="button" aria-label="Remove filter '+c[1]+'">'+c[1]+' <span aria-hidden="true">×</span></button>'}).join('')+(ch.length?'<button class="more" id="clr" type="button">Clear all</button>':'');}
function reset(){st.q='';st.fmt='all';st.lang='all';st.author='all';$('#q').value='';$('#author').value='all';sync();render()}
function sync(){$$('[data-fmt]').forEach(function(b){b.setAttribute('aria-pressed',b.dataset.fmt==st.fmt)});$$('[data-lang]').forEach(function(b){b.setAttribute('aria-pressed',b.dataset.lang==st.lang)})}
$('#q').addEventListener('input',function(e){st.q=e.target.value.trim();render()});
$$('[data-fmt]').forEach(function(b){b.onclick=function(){st.fmt=b.dataset.fmt;sync();render()}});
$$('[data-lang]').forEach(function(b){b.onclick=function(){st.lang=b.dataset.lang;sync();render()}});
$('#author').onchange=function(e){st.author=e.target.value;render()};$('#sort').onchange=function(e){st.sort=e.target.value;render()};
$('#morebtn').onclick=function(){var p=$('#extra');p.hidden=!p.hidden;this.setAttribute('aria-expanded',!p.hidden)};
document.addEventListener('click',function(e){var c=e.target.closest('.chip');if(c){var k=c.dataset.k;if(k=='q'){st.q='';$('#q').value=''}else if(k=='author'){st.author='all';$('#author').value='all'}else st[k]='all';sync();render()}
if(e.target.id=='clr'||e.target.id=='clr2')reset()});
var p=new URLSearchParams(location.search);if(p.get('fmt')){st.fmt=p.get('fmt');}if(p.get('lang'))st.lang=p.get('lang');if(p.get('q')){st.q=p.get('q');$('#q').value=st.q}
sync();render()}
/* reader */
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
