(function(){
var P=["Every afternoon, as they were coming from school, the children used to go and play in the Giant’s garden.",
"It was a large lovely garden, with soft green grass. Here and there over the grass stood beautiful flowers like stars, and there were twelve peach-trees that in the springtime broke out into delicate blossoms of pink and pearl, and in the autumn bore rich fruit. The birds sat on the trees and sang so sweetly that the children used to stop their games in order to listen to them. “How happy we are here!” they cried to each other.",
"One day the Giant came back. He had been to visit his friend the Cornish ogre, and had stayed with him for seven years. After the seven years were over he had said all that he had to say, for his conversation was limited, and he determined to return to his own castle. When he arrived he saw the children playing in the garden.",
"“What are you doing here?” he cried in a very gruff voice, and the children ran away.",
"“My own garden is my own garden,” said the Giant; “any one can understand that, and I will allow nobody to play in it but myself.” So he built a high wall all round it, and put up a notice-board.",
"@NOTICE","He was a very selfish Giant.",
"The poor children had now nowhere to play. They tried to play on the road, but the road was very dusty and full of hard stones, and they did not like it. They used to wander round the high wall when their lessons were over, and talk about the beautiful garden inside. “How happy we were there,” they said to each other.",
"Then the Spring came, and all over the country there were little blossoms and little birds. Only in the garden of the Selfish Giant it was still Winter. The birds did not care to sing in it as there were no children, and the trees forgot to blossom. Once a beautiful flower put its head out from the grass, but when it saw the notice-board it was so sorry for the children that it slipped back into the ground again, and went off to sleep. The only people who were pleased were the Snow and the Frost.",
"“Spring has forgotten this garden,” they cried, “so we will live here all the year round.” The Snow covered up the grass with her great white cloak, and the Frost painted all the trees silver. Then they invited the North Wind to stay with them, and he came. He was wrapped in furs, and he roared all day about the garden, and blew the chimney-pots down. “This is a delightful spot,” he said, “we must ask the Hail on a visit.” So the Hail came. Every day for three hours he rattled on the roof of the castle till he broke most of the slates, and then he ran round and round the garden as fast as he could go. He was dressed in grey, and his breath was like ice.",
"“I cannot understand why the Spring is so late in coming,” said the Selfish Giant, as he sat at the window and looked out at his cold white garden; “I hope there will be a change in the weather.”",
"But the Spring never came, nor the Summer. The Autumn gave golden fruit to every garden, but to the Giant’s garden she gave none. “He is too selfish,” she said. So it was always Winter there, and the North Wind, and the Hail, and the Frost, and the Snow danced about through the trees."];
function flowHTML(){var h='<h2>The Selfish Giant</h2><p class="by">Oscar Wilde, 1888. Excerpt.</p>',f=true;
P.forEach(function(p){if(p=='@NOTICE')h+='<p class="notice" role="note">TRESPASSERS<br>WILL BE<br>PROSECUTED</p>';else{h+='<p'+(f?' class="first"':'')+'>'+p+'</p>';f=false}});return h}
var $=function(s,r){return (r||document).querySelector(s)};
var stage=$('#stage'),book=$('#book'),tilt=$('#tilt'),desk=$('.desk'),range=$('#range');
var S={t:0,L:0,n:0,single:false,scale:1,pw:0,ph:0,leaves:[]},busy=false,reduce=matchMedia('(prefers-reduced-motion:reduce)').matches;
function clamp(v,a,b){return Math.max(a,Math.min(b,v))}
function dims(){var vw=innerWidth,vh=innerHeight,single=vw<=900,availH=Math.max(400,vh-(single?300:335)),pw,ph;
if(single){pw=Math.min(vw-28,440);ph=Math.min(availH,pw*1.55);pw=Math.min(pw,ph/1.25)}else{pw=Math.min((vw-140)/2,availH/1.42,520);ph=pw*1.42}
S.single=single;S.pw=Math.round(pw);S.ph=Math.round(ph);S.pad=Math.round(clamp(S.pw*.095,26,48));
S.fs=(single?16.5:clamp(S.pw/26,14,19))*S.scale;
book.className='book'+(single?' single':'');
var st=book.style;st.setProperty('--pw',S.pw+'px');st.setProperty('--ph',S.ph+'px');st.setProperty('--pad',S.pad+'px');st.setProperty('--fs',S.fs+'px');
tilt.style.setProperty('--pw',S.pw+'px');stage.style.setProperty('--sh',(S.ph+(single?56:70))+'px')}
function measure(){var m=document.createElement('div');m.className='measure';m.style.cssText='--pw:'+S.pw+'px;--ph:'+S.ph+'px;--pad:'+S.pad+'px;--fs:'+S.fs+'px';m.innerHTML='<div class="flow">'+flowHTML()+'</div>';document.body.appendChild(m);
var f=m.firstChild,gap=S.pad*2,n=Math.max(1,Math.round((f.scrollWidth+gap)/S.pw));document.body.removeChild(m);return n}
function page(i){return '<div class="pg" data-pg="'+i+'"><span class="pn">'+(i+1)+'</span><i class="shade"></i></div>'}
/* virtualised pages: only leaves near the reader's position hold text */
function fill(pg,on){var f=pg.firstChild;if(on&&!pg.querySelector('.flow')){var d=document.createElement('div');d.className='flow';d.style.transform='translateX('+(-pg.dataset.pg*S.pw)+'px)';d.innerHTML=flowHTML();pg.insertBefore(d,pg.firstChild)}else if(!on){var o=pg.querySelector('.flow');if(o)pg.removeChild(o)}}
function hydrate(a,b){S.leaves.forEach(function(lf,j){var on=(j>=a-2&&j<=a+2)||(j>=b-2&&j<=b+2);if(lf._on===on)return;lf._on=on;[].forEach.call(lf.querySelectorAll('.pg'),function(p){fill(p,on)})})}
function face(cls,inner){return '<div class="face '+cls+'">'+inner+'<i class="shade"></i></div>'}
function build(keep){var ratio=S.L?S.t/S.L:0;dims();S.n=measure();var n=S.n,leaves=[],html='';
var coverF=face('front cover','<img src="../shared/covers-opt/c00-320.webp" srcset="../shared/covers-opt/c00-240.webp 240w, ../shared/covers-opt/c00-320.webp 320w" sizes="320px" alt="">');
var inside=face('back inside','<div class="plate"><b>Ex libris</b><span>This copy belongs to</span><i></i></div>');
function pf(i){return face('front',page(i).replace('<i class="shade"></i></div>','</div>'))}
function pb(i){return face('back',page(i).replace('<i class="shade"></i></div>','</div>'))}
function end(c){return face(c,'<div class="endpg" style="position:absolute;inset:0"><p>End of excerpt</p></div>')}
var blank=face('back','');
if(S.single){leaves.push([coverF,inside.replace('inside','inside inside')]);for(var j=0;j<n;j++)leaves.push([pf(j),blank]);S.L=leaves.length}
else{leaves.push([coverF,inside]);for(var k=0;k<Math.ceil(n/2);k++)leaves.push([pf(2*k),2*k+1<n?pb(2*k+1):end('back')]);S.L=leaves.length}
html='<div class="blk l"></div><div class="blk r"></div><div class="backboard">Earnalism edition</div>';
leaves.forEach(function(l,i){html+='<div class="leaf" data-i="'+i+'">'+l[0]+l[1]+'</div>'});
book.innerHTML=html;S.leaves=[].slice.call(book.querySelectorAll('.leaf'));
S.t=keep?clamp(Math.round(ratio*S.L),0,S.L):0;range.max=S.L;apply(false)}
function label(){var t=S.t,n=S.n,L=S.L;if(t==0)return'Cover';if(t==L)return'The end';
if(S.single)return'Page '+t+' of '+n;var r=2*(t-1),l=r-1;return l<0?'Page 1 of '+n:'Pages '+(l+1)+(r<n?'–'+(r+1):'')+' of '+n}
function edges(){var rb=$('.blk.r'),lb=$('.blk.l'),rr=Math.min(14,(S.L-S.t)*2),ll=Math.min(14,S.t*2),a=[],b=[];
for(var i=1;i<=rr;i++)a.push(i+'px '+i*.6+'px 0 '+(i%2?'#e9dfc8':'#d6c8aa'));for(i=1;i<=ll;i++)b.push((-i)+'px '+i*.6+'px 0 '+(i%2?'#e9dfc8':'#d6c8aa'));
rb.style.boxShadow=a.join(',')||'none';lb.style.boxShadow=b.join(',')||'none';rb.style.visibility=S.t>=S.L?'hidden':'visible';lb.style.visibility=(S.t<=0||S.single)?'hidden':'visible'}
function apply(anim,moving){var t=S.t,L=S.L;hydrate(t,moving?S.pt:t);S.pt=t;S.leaves.forEach(function(lf,j){var turned=j<t;lf.style.transform='rotateY('+(turned?-180:0)+'deg)';
lf.style.zIndex=(moving&&moving.indexOf(j)>-1)?L+3:(turned?j+1:L-j+1);
lf.style.visibility=(S.single&&j<t-1)?'hidden':'visible';lf.style.pointerEvents='none';lf.classList.toggle('turning',!!(moving&&moving.indexOf(j)>-1))});
var x=0;if(!S.single){x=t==0?-S.pw/2:(t==L?S.pw/2:0)}else{x=0}
book.style.transform='translateX('+x+'px)';
$('#where').textContent=label();$('#pgs').textContent=label();range.value=t;range.setAttribute('aria-valuetext',label());edges();
$('#prev').disabled=t<=0;$('#next').disabled=t>=L}
function go(nt){nt=clamp(nt,0,S.L);if(nt==S.t||busy)return;var a=Math.min(S.t,nt),b=Math.max(S.t,nt),mv=[];for(var j=a;j<b;j++)mv.push(j);
busy=true;S.t=nt;apply(true,mv);setTimeout(function(){busy=false;apply(false)},reduce?20:980)}
/* gestures */
var D=null;
stage.addEventListener('pointerdown',function(e){if(busy||e.button>0)return;D={x:e.clientX,y:e.clientY,t:Date.now(),dir:0,leaf:null,p:0};try{stage.setPointerCapture(e.pointerId)}catch(_){}});
stage.addEventListener('pointermove',function(e){
if(!D){if(!reduce&&e.pointerType=='mouse'){var r=stage.getBoundingClientRect();tilt.style.setProperty('--ry',((e.clientX-r.left)/r.width-.5)*10+'deg')}return}
var dx=e.clientX-D.x,dy=e.clientY-D.y;
if(!D.dir&&Math.abs(dx)>8&&Math.abs(dx)>Math.abs(dy)){var dir=dx<0?1:-1,i=dir==1?S.t:S.t-1;if(i<0||i>=S.L){D=null;return}D.dir=dir;D.leaf=S.leaves[i];D.i=i;D.leaf.classList.add('drag');D.leaf.style.zIndex=S.L+3;stage.classList.add('grabbing')}
if(D&&D.leaf){var p=clamp(Math.abs(dx)/(S.pw*(S.single?.9:1)),0,1);if(D.dir==1&&dx>0)p=0;if(D.dir==-1&&dx<0)p=0;D.p=p;var ang=D.dir==1?-180*p:-180*(1-p);D.leaf.style.transform='rotateY('+ang+'deg)';D.leaf.style.setProperty('--sh',(Math.sin(Math.abs(ang)*Math.PI/180)*.8).toFixed(2))}});
function end(e){if(!D)return;var d=D;D=null;stage.classList.remove('grabbing');
if(d.leaf){var dt=Math.max(1,Date.now()-d.t),v=Math.abs(e.clientX-d.x)/dt,done=d.p>.36||(v>.45&&d.p>.08);d.leaf.classList.remove('drag');
busy=true;S.t=done?S.t+d.dir:S.t;apply(true,[d.i]);setTimeout(function(){busy=false;apply(false)},reduce?20:980)}
else if(Math.abs(e.clientX-d.x)<8&&Math.abs(e.clientY-d.y)<8){var r=stage.getBoundingClientRect(),fx=(e.clientX-r.left)/r.width;
if(fx>.7)go(S.t+1);else if(fx<.3)go(S.t-1);else desk.classList.toggle('immersive')}}
stage.addEventListener('pointerup',end);stage.addEventListener('pointercancel',function(e){end(e)});
stage.addEventListener('pointerleave',function(e){if(!D&&!reduce)tilt.style.setProperty('--ry','0deg')});
document.addEventListener('keydown',function(e){if(e.target.tagName=='INPUT'&&e.key.indexOf('Arrow')==0)return;
if(e.key=='ArrowRight'||e.key=='PageDown'||e.key==' '&&e.target==document.body){go(S.t+1);e.preventDefault()}
else if(e.key=='ArrowLeft'||e.key=='PageUp'){go(S.t-1);e.preventDefault()}else if(e.key=='Home')go(0);else if(e.key=='End')go(S.L)});
$('#next').onclick=function(){go(S.t+1)};$('#prev').onclick=function(){go(S.t-1)};
range.oninput=function(){go(+range.value)};
/* comfort */
var ctl=$('#ctl2'),aa=$('#aa');aa.onclick=function(){var o=ctl.classList.toggle('open');aa.setAttribute('aria-expanded',o)};
document.addEventListener('keydown',function(e){if(e.key=='Escape'&&ctl.classList.contains('open')){ctl.classList.remove('open');aa.setAttribute('aria-expanded',false);aa.focus()}});
$('#smaller').onclick=function(){S.scale=Math.max(.85,S.scale-.1);$('#fsv').textContent=Math.round(S.scale*100)+'%';build(true)};
$('#larger').onclick=function(){S.scale=Math.min(1.4,S.scale+.1);$('#fsv').textContent=Math.round(S.scale*100)+'%';build(true)};
[].forEach.call(document.querySelectorAll('[data-theme]'),function(b){b.onclick=function(){desk.dataset.theme=b.dataset.theme;[].forEach.call(document.querySelectorAll('[data-theme]'),function(x){x.setAttribute('aria-pressed',x==b)})}});
var rz;addEventListener('resize',function(){clearTimeout(rz);rz=setTimeout(function(){build(true)},180)});
(document.fonts&&document.fonts.ready?document.fonts.ready:Promise.resolve()).then(function(){build(false);var q=new URLSearchParams(location.search).get('t');if(q)go(+q)});
window.__book=S;window.__go=go;
})();
