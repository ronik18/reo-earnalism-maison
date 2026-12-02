/* Concept D prototype behaviour. No network calls; state is local only. */
(function(){
  var $=function(s,r){return (r||document).querySelector(s)};
  var $$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
  var reduce=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function store(k,v){try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v)}catch(e){return null}}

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
      enShelf.innerHTML=en.map(function(b){return '<li><a href="book.html?id='+b.id+'"><img class="cover" src="../shared/'+b.cover+'" alt="Cover of '+esc(b.title)+'" width="208" height="312" loading="lazy"><h3>'+esc(b.title)+'</h3><p class="by">'+esc(b.author)+'</p></a></li>'}).join('');
      bnIndex.innerHTML=bn.map(function(b){return '<li><a href="book.html?id='+b.id+'" lang="bn"><img src="../shared/'+b.cover+'" alt="Cover of '+esc(b.title)+'" width="56" height="84" loading="lazy"><span><strong>'+esc(b.title)+'</strong><span>'+esc(b.author)+(b.format.indexOf('Listen')>-1?' · Read and listen':'')+'</span></span></a></li>'}).join('');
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
      var c=$('#book-cover');c.src='../shared/'+b.cover;c.alt='Cover of '+b.title;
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
    var size=Number(store('cd-size'))||(window.innerWidth<600?19:20);
    var lh=store('cd-lh')||'1.7';
    var theme=store('cd-theme')||'paper';
    function apply(){
      size=Math.max(16,Math.min(30,size));
      body.style.setProperty('--read-size',size+'px');
      body.style.setProperty('--read-lh',lh);
      body.classList.remove('theme-sage','theme-night');
      if(theme!=='paper')body.classList.add('theme-'+theme);
      $('#size-out').textContent=size+' px';
      $$('input[name=lh]').forEach(function(i){i.checked=i.value===lh});
      $$('input[name=theme]').forEach(function(i){i.checked=i.value===theme});
      store('cd-size',size);store('cd-lh',lh);store('cd-theme',theme);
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
      if(y>lastY+6&&y>120&&gate>window.innerHeight*.6)hide();
      else if(y<lastY-6||y>=max-4)show();
      lastY=y;
    },{passive:true});
    ['mousemove','keydown'].forEach(function(e){document.addEventListener(e,show,{passive:true})});
    reader.addEventListener('click',function(){top.classList.contains('is-hidden')?show():hide()});
    schedule();
  }
})();
