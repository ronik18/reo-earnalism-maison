(function(){
  var $=function(s,r){return (r||document).querySelector(s)};
  var dlg=$('#proto');
  document.addEventListener('click',function(e){
    var a=e.target.closest&&e.target.closest('[data-proto]');
    if(a&&dlg&&dlg.showModal){e.preventDefault();dlg.showModal();}
  });
  var pc=$('#protoClose'); if(pc) pc.addEventListener('click',function(){dlg.close()});
  var mb=$('.menu-btn'),nav=$('#nav');
  if(mb&&nav) mb.addEventListener('click',function(){
    var o=nav.classList.toggle('open'); mb.setAttribute('aria-expanded',o);
  });
  var q=$('#q'); if(!q) return;
  var fl=$('#fl'),ff=$('#ff'),fa=$('#fa'),items=[].slice.call(document.querySelectorAll('#shelf>li'));
  var count=$('#count'),empty=$('#empty'),shelf=$('#shelf');
  var p=new URLSearchParams(location.search); if(p.get('format')==='Listen') ff.value='Listen';
  function run(){
    var s=q.value.trim().toLowerCase(),n=0;
    items.forEach(function(li){
      var ok=(!s||li.dataset.q.indexOf(s)>-1||li.dataset.author.toLowerCase().indexOf(s)>-1)&&
        (!fl.value||li.dataset.lang===fl.value)&&(!ff.value||li.dataset.fmt.indexOf(ff.value)>-1)&&
        (!fa.value||li.dataset.author===fa.value);
      li.hidden=!ok; if(ok)n++;
    });
    count.textContent=n+(n===1?' edition':' editions'); empty.hidden=n>0; shelf.hidden=n===0;
  }
  [q,fl,ff,fa].forEach(function(el){el.addEventListener('input',run)});
  $('#clear').addEventListener('click',function(){q.value='';fl.value=ff.value=fa.value='';run();q.focus()});
  run();
})();
