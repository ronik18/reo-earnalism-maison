(function(){
  var b=document.body,$=function(s){return document.querySelector(s)};
  var size=20,btn=$('#comfort'),panel=$('#panel');
  try{var s=JSON.parse(sessionStorage.getItem('cb-reader')||'{}');}catch(e){var s={}}
  if(s.size)size=s.size;
  function save(){try{sessionStorage.setItem('cb-reader',JSON.stringify({size:size,lh:getComputedStyle(b).getPropertyValue('--rl').trim(),th:b.dataset.theme}))}catch(e){}}
  function apply(){b.style.setProperty('--rs',size+'px');$('#sizeout').textContent=size;save()}
  btn.addEventListener('click',function(){var o=panel.hidden;panel.hidden=!o;btn.setAttribute('aria-expanded',o)});
  $('#smaller').addEventListener('click',function(){size=Math.max(16,size-2);apply()});
  $('#bigger').addEventListener('click',function(){size=Math.min(30,size+2);apply()});
  document.querySelectorAll('input[name=lh]').forEach(function(r){r.addEventListener('change',function(){b.style.setProperty('--rl',r.value);save()})});
  document.querySelectorAll('input[name=th]').forEach(function(r){r.addEventListener('change',function(){b.dataset.theme=r.value;save()})});
  $('#signin').addEventListener('click',function(){$('#proto').showModal()});
  var bar=$('#bar');
  function prog(){var h=document.documentElement,m=h.scrollHeight-h.clientHeight;bar.style.width=(m>0?Math.min(100,h.scrollTop/m*100):0)+'%'}
  addEventListener('scroll',prog,{passive:true});apply();prog();
})();
