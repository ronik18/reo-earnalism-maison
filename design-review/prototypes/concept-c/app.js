function cset(c){var n=c.slice(-6,-4),b='../shared/covers-opt/c'+n+'-';return b+'160.webp 160w, '+b+'240.webp 240w, '+b+'320.webp 320w'}
/* Concept C prototype behaviour. No network calls; state is local only. */
(function(){
  var $=function(s,r){return (r||document).querySelector(s)};
  var $$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
  function store(k,v){try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v)}catch(e){return null}}

  /* ── interface-language toggle (prototype: labels only; native-speaker review needed) ── */
  var D={home:'প্রথম পাতা',library:'পাঠাগার',pass:'পাস',signin:'সাইন ইন',start:'বিনামূল্যে পড়া শুরু করুন',
    preview:'বিনামূল্যে নমুনা পড়ুন',read:'পড়ুন',listen:'শুনুন',learn:'শিখুন',search:'খুঁজুন',lang:'ভাষা',format:'ধরন',
    author:'লেখক',more:'আরও ফিল্টার',all:'সব',back:'ফিরে যান',signfree:'বিনামূল্যে সাইন ইন করুন',browse:'পাঠাগার ঘুরে দেখুন',
    explore:'পাঠাগার দেখুন',classic:'একটি ক্লাসিক খুলুন',seeall:'সব দেখুন',today:'আজকের পাঠ',comfort:'পড়ার সুবিধা',
    theme:'থিম',size:'অক্ষরের মাপ',notes:'পাশের টীকা',h1:'গল্পের এক জগৎ নিয়ে চলুন আপনার দিনে',
    note:'টীকা যোগ করুন',cancel:'বন্ধ করুন'};
  function setLang(l){
    $$('[data-i]').forEach(function(e){
      var k=e.getAttribute('data-i');
      if(e.__en===undefined)e.__en=e.textContent;
      if(l==='bn'&&D[k]){e.textContent=D[k];e.setAttribute('lang','bn')}
      else{e.textContent=e.__en;e.removeAttribute('lang')}
    });
    $$('.langtoggle button').forEach(function(b){b.setAttribute('aria-pressed',String(b.getAttribute('data-l')===l))});
    store('ea-c-lang',l);
  }
  $$('.langtoggle button').forEach(function(b){b.addEventListener('click',function(){setLang(b.getAttribute('data-l'))})});
  if(store('ea-c-lang')==='bn')setLang('bn');

  /* ── library filtering ── */
  var lib=$('#library');
  if(lib){
    var q=$('#q'),lg=$('#lg'),fm=$('#fm'),au=$('#au'),items=$$('#library li[data-title]'),count=$('#count'),empty=$('#empty');
    var params=new URLSearchParams(location.search);if(params.get('format'))fm.value=params.get('format');
    function run(){
      var t=q.value.trim().toLowerCase(),n=0,c={bn:0,en:0};
      items.forEach(function(li){
        var ok=(!lg.value||li.dataset.lang===lg.value)&&(!fm.value||li.dataset.fmt.indexOf(fm.value)>=0)&&
          (!au.value||li.dataset.author===au.value)&&(!t||(li.dataset.title+' '+li.dataset.author).toLowerCase().indexOf(t)>=0);
        li.hidden=!ok;if(ok){n++;c[li.dataset.lang]++}
      });
      $$('.group').forEach(function(g){var l=g.dataset.lang;g.hidden=!c[l];$('.gn',g).textContent=c[l]});
      count.textContent=n+(n===1?' edition shown':' editions shown');empty.hidden=n>0;
    }
    [q,lg,fm,au].forEach(function(e){e.addEventListener('input',run)});run();
  }

  /* ── book page for titles without a written detail page (catalogue data only) ── */
  var bk=$('#book');
  if(bk&&window.EA_BOOKS){
    var id=new URLSearchParams(location.search).get('id');
    if(id!==null&&bk.dataset.id!==id){
      var b=window.EA_BOOKS[+id];
      if(b){
        $('#bk-img').src='../shared/'+b.cover;$('#bk-img').srcset=cset(b.cover);$('#bk-img').alt='Cover of '+b.title;
        var h=$('#bk-title');h.textContent=b.title;h.setAttribute('lang',b.lang);
        var by=$('#bk-by');by.textContent=b.author;by.setAttribute('lang',b.lang);
        $('#bk-blurb').textContent='Catalogue data only in this prototype. The edition’s description is not reproduced here.';
        $('#bk-blurb').setAttribute('lang','en');$('#bk-facts').hidden=true;document.title=b.title+' · Concept C';
        $$('.only-detail').forEach(function(e){e.hidden=true});
      }
    }
  }

  /* ── sign-in dialog (prototype) ── */
  var dlg=$('#signin');
  $$('[data-signin]').forEach(function(b){b.addEventListener('click',function(e){if(dlg&&dlg.showModal){e.preventDefault();dlg.showModal()}})});
  if(dlg)$$('[data-close]',dlg).forEach(function(b){b.addEventListener('click',function(){dlg.close()})});

  /* ── reader ── */
  var rd=$('#reader');
  if(rd){
    var nd=$('.nd');if(nd&&window.innerWidth<=1100)nd.removeAttribute('open');
    var lk='ea-c-lead-'+rd.dataset.lang,size=+(store('ea-c-size')||22),lead=store(lk)||rd.dataset.lead0,theme=store('ea-c-theme')||'parchment';
    function apply(){
      rd.style.setProperty('--rsize',size+'px');
      rd.style.setProperty('--rlead',lead);
      rd.dataset.theme=theme;document.body.style.setProperty('--rbg',rd.dataset.theme==='lamp'?'#1D1519':rd.dataset.theme==='white'?'#fff':'');
      $$('[data-theme-btn]').forEach(function(b){b.setAttribute('aria-pressed',String(b.dataset.themeBtn===theme))});
      $$('[data-lead]').forEach(function(b){b.setAttribute('aria-pressed',String(b.dataset.lead===lead))});
      $('#sz').textContent=size+' px';
      var bar=$('.rbar');bar.style.background=getComputedStyle(rd).backgroundColor;bar.style.color=getComputedStyle(rd).color;
    }
    $('#minus').addEventListener('click',function(){size=Math.max(18,size-2);store('ea-c-size',size);apply()});
    $('#plus').addEventListener('click',function(){size=Math.min(32,size+2);store('ea-c-size',size);apply()});
    $$('[data-theme-btn]').forEach(function(b){b.addEventListener('click',function(){theme=b.dataset.themeBtn;store('ea-c-theme',theme);apply()})});
    $$('[data-lead]').forEach(function(b){b.addEventListener('click',function(){lead=b.dataset.lead;store(lk,lead);apply()})});
    apply();
    var prog=$('.prog i');
    function onScroll(){var r=rd.getBoundingClientRect(),h=rd.offsetHeight-window.innerHeight;var p=h>0?Math.min(1,Math.max(0,-r.top/h)):1;prog.style.width=(p*100)+'%';$('#pct').textContent=Math.round(p*100)+'%'}
    window.addEventListener('scroll',onScroll,{passive:true});onScroll();
    /* margin notes: pick a paragraph (select or click), write, pin */
    var paras=$$('.para'),sel=$('#nsel'),ta=$('#ntext');
    paras.forEach(function(p,i){var o=document.createElement('option');o.value=i;o.textContent='¶ '+(i+1);sel.appendChild(o);p.addEventListener('click',function(){sel.value=i})});
    $('#nadd').addEventListener('click',function(){
      var v=ta.value.trim();if(!v)return;
      var p=paras[+sel.value],a=document.createElement('aside');a.className='mnote';a.setAttribute('aria-label','Margin note, paragraph '+(+sel.value+1));
      var b=document.createElement('b');b.textContent='Note · ¶ '+(+sel.value+1);var s=document.createElement('span');s.textContent=v;
      a.appendChild(b);a.appendChild(s);p.appendChild(a);ta.value='';
    });
  }
})();
