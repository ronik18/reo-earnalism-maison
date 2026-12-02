(function(){
  var b=document.body,$=function(s){return document.querySelector(s)};
  var key=b.dataset.key||'cb-reader',size=parseInt(b.dataset.size||'20',10),btn=$('#comfort'),panel=$('#panel');
  try{var s=JSON.parse(sessionStorage.getItem(key)||'{}');}catch(e){var s={}}
  if(s.size)size=s.size;if(s.lh){b.style.setProperty('--rl',s.lh);var rr=document.querySelector('input[name=lh][value="'+s.lh+'"]');if(rr)rr.checked=true}if(s.th){b.dataset.theme=s.th;var tr=document.querySelector('input[name=th][value="'+s.th+'"]');if(tr)tr.checked=true}else if(b.dataset.lh){b.style.setProperty('--rl',b.dataset.lh)}
  function save(){try{sessionStorage.setItem(key,JSON.stringify({size:size,lh:getComputedStyle(b).getPropertyValue('--rl').trim(),th:b.dataset.theme}))}catch(e){}}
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
