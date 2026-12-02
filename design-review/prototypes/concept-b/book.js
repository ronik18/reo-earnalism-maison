function cset(c){var n=c.slice(-6,-4),b='../shared/covers-opt/c'+n+'-';return b+'160.webp 160w, '+b+'240.webp 240w, '+b+'320.webp 320w'}
(function(){
  var id=parseInt(new URLSearchParams(location.search).get('b')||'0',10),B=window.BOOKS,b=B[id]||B[0];
  var t=document.getElementById('btitle'),a=document.getElementById('bauthor');
  t.textContent=b.title;a.textContent=b.author;
  if(b.lang==='bn'){t.lang='bn';a.lang='bn';document.getElementById('blang').textContent='Bengali';}
  var c=document.getElementById('bcover');c.src='../shared/'+b.cover;c.srcset=cset(b.cover);c.alt='Cover of '+b.title;
  document.title=b.title+' · Earnalism (Concept B)';
  if(b.id!==0){document.getElementById('bsum').hidden=true;document.getElementById('openlines').hidden=true;}
  var m=document.getElementById('more');
  B.filter(function(x){return x.id!==b.id}).slice(0,6).forEach(function(x){
    var li=document.createElement('li');
    li.innerHTML='<a href="book.html?b='+x.id+'" style="text-decoration:none"><img src="../shared/'+x.cover+'" srcset="'+cset(x.cover)+'" sizes="160px" loading="lazy" decoding="async" width="320" height="480" alt="Cover of '+x.title+'"><span class="t"'+(x.lang==='bn'?' lang="bn"':'')+'>'+x.title+'</span></a>';
    m.appendChild(li);
  });
})();
