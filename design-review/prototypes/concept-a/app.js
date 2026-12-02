function cset(c){var n=c.slice(-6,-4),b='../shared/covers-opt/c'+n+'-';return b+'160.webp 160w, '+b+'240.webp 240w, '+b+'320.webp 320w'}
/* Concept A prototype behaviour. No network calls; data comes from data.js (real catalogue titles). */
(function(){
  var $=function(s,r){return (r||document).querySelector(s)}, $$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
  // menu
  var top=$('.top'), mb=$('.menu-btn');
  if(mb){mb.addEventListener('click',function(){var o=top.classList.toggle('open');mb.setAttribute('aria-expanded',o);mb.textContent=o?'Close':'Menu'});
    document.addEventListener('keydown',function(e){if(e.key==='Escape'&&top.classList.contains('open')){top.classList.remove('open');mb.setAttribute('aria-expanded','false');mb.textContent='Menu';mb.focus()}})}
  // prototype dialog for links that would leave the prototype
  var dlg=$('#proto');
  $$('[data-proto]').forEach(function(a){a.addEventListener('click',function(e){e.preventDefault();if(dlg&&dlg.showModal)dlg.showModal()})});
  var pc=$('#protoClose'); if(pc)pc.addEventListener('click',function(){dlg.close()});
  if(dlg)dlg.addEventListener('click',function(e){if(e.target===dlg)dlg.close()});
  var B=window.BOOKS||[], byId=function(i){return B.filter(function(b){return b.id==i})[0]};
  var esc=function(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})};

  // home: a spine pulls its cover forward in the viewer
  var pull=$('#pullImg');
  if(pull){$$('.spines a').forEach(function(a){var go=function(){var b=byId(a.dataset.i);pull.src='../shared/'+b.cover;pull.srcset=cset(b.cover);$('#pullT').textContent=b.title;$('#pullT').lang=b.lang;$('#pullA').textContent=b.author;$('#pullLink').href='book.html?id='+b.id;$('#pullL').href='book.html?id='+b.id};a.addEventListener('mouseenter',go);a.addEventListener('focus',go)})}

  // library: catalogue drawer filters the shelf
  var shelves=$('#shelves');
  if(shelves){
    var f=$('#finder'), q=$('#q');
    var val=function(n){var e=f.querySelector('input[name='+n+']:checked');return e?e.value:''};
    var render=function(){
      var term=q.value.trim().toLowerCase(), l=val('lang'), fm=val('fmt'), au=val('auth');
      var m=B.filter(function(b){
        if(l&&b.lang!==l)return false; if(fm==='Listen'&&b.format.indexOf('Listen')<0)return false;
        if(au&&au.split('|').indexOf(b.author)<0)return false;
        if(term&&(b.title+' '+b.author).toLowerCase().indexOf(term)<0)return false; return true});
      var out='';
      [['bn','Bengali'],['en','English']].forEach(function(g){
        var list=m.filter(function(b){return b.lang===g[0]}); if(!list.length)return;
        out+='<section aria-labelledby="sh-'+g[0]+'"><div class="shelf-h"><h2 id="sh-'+g[0]+'">'+g[1]+'</h2><span>'+list.length+(list.length===1?' edition':' editions')+'</span></div><ul class="books">'+
          list.map(function(b,n){return '<li><a href="book.html?id='+b.id+'"><img src="../shared/'+b.cover+'" srcset="'+cset(b.cover)+'" sizes="(max-width:560px) 45vw, 224px" alt="" width="320" height="480"'+(n<4?'':' loading="lazy"')+'><span class="pl" aria-hidden="true"></span><span class="t" lang="'+b.lang+'">'+esc(b.title)+'</span><span class="a" lang="'+b.lang+'">'+esc(b.author)+'</span>'+(b.format.indexOf('Listen')>-1?'<span class="f">Read and listen</span>':'')+'</a></li>'}).join('')+'</ul></section>'});
      shelves.innerHTML=out; $('#empty').hidden=m.length>0;
      $('#count').textContent=m.length+(m.length===1?' edition':' editions');
    };
    f.addEventListener('input',render); f.addEventListener('change',render);
    var clear=function(){f.reset();render();q.focus()}; $('#clear').addEventListener('click',clear); $('#clear2').addEventListener('click',clear);
    render();
  }

  // book detail
  var bt=$('#bTitle');
  if(bt){
    var id=+(new URLSearchParams(location.search).get('id')||0); var b=byId(id)||byId(0);
    document.title=b.title+' · Earnalism (Concept A)';
    var cover=$('#bCover'); cover.src='../shared/'+b.cover;cover.srcset=cset(b.cover); cover.alt='Cover of '+b.title;
    bt.textContent=b.title; bt.lang=b.lang; $('#bBy').textContent=b.author; $('#bBy').lang=b.lang;
    var d=$('#bDesc'); if(DESC[b.id]){d.textContent=DESC[b.id];d.lang=b.lang} else d.hidden=true;
    var mt=META[b.id]; $('#bLen').textContent=mt?mt[0]:'Not shown in this prototype'; $('#bLang').textContent=b.lang==='bn'?'বাংলা':'English'; if(b.lang==='bn')$('#bLang').lang='bn';
    var r=$('#bRead');
    if(READER[b.id]){r.href=READER[b.id]} else {r.replaceWith(Object.assign(document.createElement('p'),{className:'fine',textContent:'The free preview of this edition is not part of this prototype.'}));$('#bNote').hidden=true}
    var fp=$('#first'); if(b.id===1){var t=$('.fp-text',fp);t.lang='bn';t.innerHTML='<p class="bn-lead">'+esc(window.DESC[1])+'</p><a class="link" href="reader-bn.html" lang="en">Continue reading</a>'} else if(b.id!==0)fp.hidden=true;
    var others=B.filter(function(x){return x.id!==b.id}).slice(0,6);
    $('#mini').innerHTML=others.map(function(x){return '<li><a href="book.html?id='+x.id+'"><img src="../shared/'+x.cover+'" srcset="'+cset(x.cover)+'" sizes="120px" decoding="async" alt="" width="320" height="480" loading="lazy"><span class="pl" aria-hidden="true"></span><span class="t" lang="'+x.lang+'">'+esc(x.title)+'</span></a></li>'}).join('');
  }
})();
