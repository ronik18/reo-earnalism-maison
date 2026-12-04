function cset(c){var n=c.slice(-6,-4),b='../shared/covers-opt/c'+n+'-';return b+'160.webp 160w, '+b+'240.webp 240w, '+b+'320.webp 320w'}
/* Concept D prototype behaviour. No network calls; state is local only. */
(function(){
  var $=function(s,r){return (r||document).querySelector(s)};
  var $$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
  var reduce=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function store(k,v){try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v)}catch(e){return null}}

  /* rooms: the shell re-tones by the user's choice (never automatic) */
  var ROOM_NOTES={morning:'Light and open. Begin with one page.',evening:'Lamps low. One more chapter?',night:'Quiet hours. Read slowly.'};
  function setRoom(r){
    if(r!=='evening'&&r!=='night')r='morning';
    if(r==='morning')document.documentElement.removeAttribute('data-room');else document.documentElement.setAttribute('data-room',r);
    store('cd-room',r);
    $$('.room').forEach(function(b){b.setAttribute('aria-pressed',String(b.getAttribute('data-room')===r))});
    var n=$('#room-note');if(n)n.textContent=ROOM_NOTES[r];
  }
  $$('.room').forEach(function(b){b.addEventListener('click',function(){setRoom(b.getAttribute('data-room'))})});
  if($('.room'))setRoom(store('cd-room')||'morning');

  var greet=$('#greet');
  if(greet){var hr=new Date().getHours();greet.textContent=(hr<12?'Good morning':hr<18?'Good afternoon':'Good evening')+' \u00b7 The Earnalism reading room'}

  /* continue-reading ritual: local state only, written by the reader */
  var quiet=$('#quiet');
  if(quiet){
    var prog=null;try{prog=JSON.parse(store('cd-progress')||'null')}catch(e){}
    if(prog&&prog.pct>0&&prog.pct<100&&prog.href){
      $('#quiet-h').textContent='Where you left off';
      $('#quiet-title').textContent=prog.title;$('#quiet-by').textContent=prog.by||'';
      if(prog.lang)$('#quiet-title').setAttribute('lang',prog.lang);
      $('#quiet-excerpt').hidden=true;
      $('#quiet-btn').textContent='Continue reading';$('#quiet-btn').setAttribute('href',prog.href);
      $('#quiet-more').hidden=true;$('#quiet-meta').hidden=true;
      var rs=$('#resume');rs.hidden=false;$('#resume-fill').style.width=prog.pct+'%';
      $('#resume-txt').textContent=prog.pct+'% of the free preview. Prototype: this place is kept on this device only.';
    }
  }

  /* shelf scroll buttons */
  $$('[data-scroll]').forEach(function(btn){
    btn.addEventListener('click',function(){
      var shelf=document.getElementById(btn.getAttribute('data-target'));
      if(!shelf)return;
      shelf.scrollBy({left:Number(btn.getAttribute('data-scroll'))*shelf.clientWidth*.8,behavior:reduce?'auto':'smooth'});
    });
  });

  /* ── library ── */
  var lib=$('#library');
  if(lib){
    var books=JSON.parse($('#books-data').textContent);
    var q=$('#q'),lang=$('#lang'),fmt=$('#fmt'),author=$('#author');
    var params=new URLSearchParams(location.search);
    if(params.get('format'))fmt.value=params.get('format');
    var enShelf=$('#en-shelf'),bnIndex=$('#bn-index'),enGroup=$('#en-group'),bnGroup=$('#bn-group'),count=$('#count'),empty=$('#empty');
    function esc(s){return s.replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
    function render(){
      var t=q.value.trim().toLowerCase(),a=author.value.trim().toLowerCase();
      var list=books.filter(function(b){
        if(lang.value&&b.lang!==lang.value)return false;
        if(fmt.value==='listen'&&b.format.indexOf('Listen')<0)return false;
        if(t&&(b.title+' '+b.author).toLowerCase().indexOf(t)<0)return false;
        if(a&&b.author.toLowerCase().indexOf(a)<0)return false;
        return true;
      });
      var en=list.filter(function(b){return b.lang==='en'}),bn=list.filter(function(b){return b.lang==='bn'});
      enShelf.innerHTML=en.map(function(b){return '<li><a href="book.html?id='+b.id+'"><img class="cover" src="../shared/'+b.cover+'" srcset="'+cset(b.cover)+'" sizes="208px" loading="lazy" decoding="async" alt=""Cover of '+esc(b.title)+'" width="208" height="312"><h3>'+esc(b.title)+'</h3><p class="by">'+esc(b.author)+'</p></a></li>'}).join('');
      bnIndex.innerHTML=bn.map(function(b){return '<li><a href="book.html?id='+b.id+'" lang="bn"><img src="../shared/'+b.cover+'" srcset="'+cset(b.cover)+'" sizes="56px" loading="lazy" decoding="async" alt="Cover of '+esc(b.title)+'" width="56" height="84"><span><strong>'+esc(b.title)+'</strong><span>'+esc(b.author)+(b.format.indexOf('Listen')>-1?' · Read and listen':'')+'</span></span></a></li>'}).join('');
      enGroup.hidden=!en.length;bnGroup.hidden=!bn.length;
      $('#en-n').textContent=en.length;$('#bn-n').textContent=bn.length;
      empty.hidden=list.length>0;
      count.textContent=list.length+(list.length===1?' edition':' editions');
    }
    ['input','change'].forEach(function(e){lib.addEventListener(e,render)});
    lib.addEventListener('submit',function(e){e.preventDefault()});
    $('#clear').addEventListener('click',function(){q.value='';lang.value='';fmt.value='';author.value='';render();q.focus()});
    render();
  }

  /* ── book detail: other ids show only the data the live catalogue exposes ── */
  var bookPage=$('#book-page');
  if(bookPage){
    var all=JSON.parse($('#books-data').textContent),id=Number(new URLSearchParams(location.search).get('id')||0),b=all[id];
    if(b&&id!==0){
      document.title='Earnalism · Concept D · '+b.title;
      var h=$('#book-title');h.textContent=b.title;h.setAttribute('lang',b.lang);
      var by=$('#book-by');by.textContent=b.author;by.setAttribute('lang',b.lang);
      var c=$('#book-cover');c.src='../shared/'+b.cover;c.srcset=cset(b.cover);c.alt='Cover of '+b.title;
      ['#book-summary','#book-sample'].forEach(function(s){var e=$(s);if(e)e.remove()});
      $('#book-facts').remove();
      var n=document.createElement('p');n.className='aside-note';
      n.textContent='Summary, length and excerpt for this edition are not part of this prototype. Only The Selfish Giant has a full sample page.';
      $('#book-actions').before(n);
    }
  }

  /* ── reader ── */
  var reader=$('#reader');
  if(reader){
    var body=document.body,top=$('#r-top'),bottom=$('#r-bottom'),panel=$('#panel'),aa=$('#aa'),bar=$('#bar'),pct=$('#pct');
    var P=body.getAttribute('data-script')==='bn'?'cd-bn-':'cd-';
    var dsize=Number(body.getAttribute('data-size'))||20;
    var size=Number(store(P+'size'))||(window.innerWidth<600?dsize-1:dsize);
    var lh=store(P+'lh')||body.getAttribute('data-lh')||'1.7';
    var room=store('cd-room');
    var theme=store('cd-theme')||(room==='night'?'night':room==='evening'?'sage':'paper');
    function apply(){
      size=Math.max(16,Math.min(30,size));
      body.style.setProperty('--read-size',size+'px');
      body.style.setProperty('--read-lh',lh);
      body.classList.remove('theme-sage','theme-night');
      if(theme!=='paper')body.classList.add('theme-'+theme);
      $('#size-out').textContent=size+' px';
      $$('input[name=lh]').forEach(function(i){i.checked=i.value===lh});
      $$('input[name=theme]').forEach(function(i){i.checked=i.value===theme});
      store(P+'size',size);store(P+'lh',lh);store('cd-theme',theme);
    }
    $('#smaller').addEventListener('click',function(){size-=2;apply()});
    $('#larger').addEventListener('click',function(){size+=2;apply()});
    $$('input[name=lh]').forEach(function(i){i.addEventListener('change',function(){lh=i.value;apply()})});
    $$('input[name=theme]').forEach(function(i){i.addEventListener('change',function(){theme=i.value;apply()})});
    apply();

    function setPanel(open){
      panel.hidden=!open;aa.setAttribute('aria-expanded',String(open));
      if(open)show();
    }
    aa.addEventListener('click',function(){setPanel(panel.hidden)});
    document.addEventListener('keydown',function(e){if(e.key==='Escape'&&!panel.hidden){setPanel(false);aa.focus()}});

    var hideT=null;
    function show(){top.classList.remove('is-hidden');bottom.classList.remove('is-hidden');clearTimeout(hideT);schedule()}
    function hide(){if(!panel.hidden)return;top.classList.add('is-hidden');bottom.classList.add('is-hidden')}
    function schedule(){clearTimeout(hideT);hideT=setTimeout(hide,3500)}
    var lastY=window.scrollY;
    window.addEventListener('scroll',function(){
      var y=window.scrollY,max=document.documentElement.scrollHeight-window.innerHeight;
      var gate=$('#gate').getBoundingClientRect().top;
      var read=Math.min(1,Math.max(0,y/Math.max(1,$('#gate').offsetTop-window.innerHeight*.5)));
      bar.style.width=(read*100)+'%';pct.textContent=Math.round(read*100)+'% of the free preview';
      var pr=Math.round(read*100);if(pr>0)store('cd-progress',JSON.stringify({title:body.getAttribute('data-book'),by:$('.byline').textContent,lang:document.querySelector('article').getAttribute('lang'),href:body.getAttribute('data-return'),pct:Math.min(pr,99)}));
      if(y>lastY+6&&y>120&&gate>window.innerHeight*.6)hide();
      else if(y<lastY-6||y>=max-4)show();
      lastY=y;
    },{passive:true});
    ['mousemove','keydown'].forEach(function(e){document.addEventListener(e,show,{passive:true})});
    reader.addEventListener('click',function(){top.classList.contains('is-hidden')?show():hide()});
    schedule();
  }

  /* sign-in (prototype: nothing is sent) */
  var auth=$('#auth');
  if(auth){
    var pw=$('#auth-password'),tg=$('#pw-toggle');
    tg.addEventListener('click',function(){var show=pw.type==='password';pw.type=show?'text':'password';tg.setAttribute('aria-pressed',String(show));tg.textContent=show?'Hide password':'Show password'});
    auth.addEventListener('submit',function(e){e.preventDefault();$('#auth-status').textContent='Prototype: nothing was sent. On the live site this would sign you in.'});
  }
  $$('[data-proto]').forEach(function(a){a.addEventListener('click',function(e){e.preventDefault();a.setAttribute('title',a.getAttribute('data-proto'))})});
})();
