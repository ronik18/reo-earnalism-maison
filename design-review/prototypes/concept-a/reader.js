/* Reading-room controls. Prototype only: preferences are not saved anywhere. */
(function(){
  var $=function(s){return document.querySelector(s)}, body=document.body, bn=$('#main').dataset.lang==='bn';
  var btn=$('#comfortBtn'), panel=$('#comfort'), sizes=[16,18,20,22,24,26,28,30], size=bn?21:20, lh={snug:bn?1.7:1.55,regular:bn?2:1.8,open:bn?2.3:2.05};
  var setSize=function(){body.style.setProperty('--fs',size/16+'rem');$('#szOut').textContent=size+' px'};
  var idx=function(){var i=sizes.indexOf(size);return i<0?2:i};
  btn.addEventListener('click',function(){var o=panel.hidden;panel.hidden=!o;btn.setAttribute('aria-expanded',o)});
  document.addEventListener('keydown',function(e){if(e.key==='Escape'&&!panel.hidden){panel.hidden=true;btn.setAttribute('aria-expanded','false');btn.focus()}});
  $('#smaller').addEventListener('click',function(){size=sizes[Math.max(0,idx()-1)];setSize()});
  $('#larger').addEventListener('click',function(){size=sizes[Math.min(sizes.length-1,idx()+1)];setSize()});
  Array.prototype.forEach.call(document.querySelectorAll('input[name=lh]'),function(r){r.addEventListener('change',function(){body.style.setProperty('--lh',lh[r.value])})});
  Array.prototype.forEach.call(document.querySelectorAll('input[name=theme]'),function(r){r.addEventListener('change',function(){body.dataset.theme=r.value})});
  body.dataset.theme='lamp'; setSize(); body.style.setProperty('--lh',lh.regular);
  var bar=$('#bar'), tick=false;
  var upd=function(){tick=false;var h=document.documentElement.scrollHeight-innerHeight;bar.style.transform='scaleX('+(h>0?Math.min(1,scrollY/h):0)+')'};
  addEventListener('scroll',function(){if(!tick){tick=true;requestAnimationFrame(upd)}},{passive:true}); upd();
})();
