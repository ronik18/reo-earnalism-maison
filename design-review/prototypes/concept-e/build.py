import json,html
B=json.load(open('../shared/books.json'))
def cv(n,sizes='(max-width:760px) 45vw,220px',alt='',lazy=True,w=240,cls=''):
    n='%02d'%n;b=f'../shared/covers-opt/c{n}-'
    return f'<img{cls} src="{b}240.webp" srcset="{b}160.webp 160w, {b}240.webp 240w, {b}320.webp 320w" sizes="{sizes}" width="240" height="360" {"loading=lazy " if lazy else ""}alt="{alt}">'
ICON={
'r':'<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 5.5C6.5 4.5 9.5 4.5 12 6c2.5-1.5 5.5-1.5 8-.5V19c-2.5-1-5.5-1-8 .5-2.5-1.5-5.5-1.5-8-.5z"/><path d="M12 6v13.5"/></svg>',
'l':'<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 14v-2a8 8 0 0 1 16 0v2"/><rect x="3" y="14" width="4.5" height="6.5" rx="1.5"/><rect x="16.5" y="14" width="4.5" height="6.5" rx="1.5"/></svg>',
'w':'<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="12.5" rx="2"/><path d="M9.5 9v4.5l4-2.25z" fill="currentColor"/><path d="M7 20.5h10"/></svg>'}
SEARCH='<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/></svg>'
QUILL='<svg class="doodle" style="left:2%;top:96px;width:120px;transform:rotate(-14deg)" viewBox="0 0 120 160" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M104 8C70 18 40 48 30 100c-2 12-3 24-4 40"/><path d="M104 8c4 30-14 62-52 78M86 22c-16 8-30 22-38 40M72 44c-10 6-20 16-26 28M26 140l-8 12 14-8"/></svg>'
STARS='<svg class="doodle" style="right:3%;bottom:150px;width:150px" viewBox="0 0 150 90" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M20 20v14M13 27h14M80 12v10M75 17h10M120 50v18M111 59h18M50 62v8M46 66h8"/><path d="M6 80c18-14 34-14 50 0s34 14 52 0" opacity=".7"/></svg>'
def head(title,cur,body='',extra=''):
    nav=''.join(f'<a href="{h}"{" aria-current=page" if k==cur else ""}>{("<i class=\"pip "+p+"\"></i>") if p else ""}{t}</a>' for k,h,t,p in [('home','index.html','Home',''),('read','reader.html','Read','r'),('listen','listen.html','Listen','l'),('watch','watch.html','Watch','w'),('lib','library.html','Library','')])
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<link rel="preload" href="../shared/fonts/cormorant-garamond-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="../shared/fonts/dm-sans-latin-standard-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="../shared/fonts/typography.css"><link rel="stylesheet" href="style.css"><script>window.BOOKS={json.dumps(B,ensure_ascii=False)}</script><script src="app.js" defer></script></head>
<body class="{body}"><a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap"><a class="logo" href="index.html" aria-label="Earnalism home"><img src="../shared/logo-560.webp" width="146" height="52" alt="Earnalism"></a><nav class="nav" aria-label="Main">{nav}</nav><span class="sp"></span><div class="q"><a class="in" href="#">Sign in</a><a class="btn" href="#">Start free</a></div></div></header><main id="main">'''
FOOT='''</main><footer class="foot"><div class="wrap"><span>Earnalism · A Reo Enterprise Venture. Concept E mock: content and availability are illustrative.</span><span><a href="#">Terms</a> &nbsp; <a href="#">Privacy</a> &nbsp; <a href="#">Contact</a></span></div></footer></body></html>'''
def bk(b,m=('r',)):
    lang='bn' if b['lang']=='bn' else 'en'
    pips=''.join(f'<i class="{k}"></i>' for k in m)
    return f'<a class="bk" href="reader.html"><span class="cv">{cv(b["id"],alt="")}<span class="pips" aria-hidden="true">{pips}</span></span><b class="{"bn" if lang=="bn" else ""}" lang="{lang}">{b["title"]}</b><small>{b["author"]}</small></a>'
EXTRA={0:('r','l','w'),4:('r','w'),10:('r','l')}
# ---------- home
shelf=''.join(bk(B[i],EXTRA.get(i,('r',))) for i in (0,1,4,10,13,3))
home=head('Earnalism · Read, listen and watch (Concept E)','home')+f'''
<section class="hero">{QUILL}<div class="wrap"><div><h1>Stories worth a <em>quiet hour.</em></h1><p class="lead">Bengali and English classics to read, listen to and watch, in one library that keeps your place.</p><div class="cta"><a class="btn" href="reader.html">Start reading free</a><a class="btn ghost" href="library.html">Browse the library</a></div><p class="note">Free to start. Pick up on any device.</p></div>
<div><div class="endpaper" role="img" aria-label="Three covers on a gilt shelf, against marbled endpaper"><svg class="corner" style="left:22px;top:22px" viewBox="0 0 34 34" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M2 32V8Q2 2 8 2h24M9 32V13Q9 9 13 9h19"/></svg><svg class="corner" style="right:22px;top:22px;transform:scaleX(-1)" viewBox="0 0 34 34" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M2 32V8Q2 2 8 2h24M9 32V13Q9 9 13 9h19"/></svg><svg class="corner" style="left:22px;bottom:22px;transform:scaleY(-1)" viewBox="0 0 34 34" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M2 32V8Q2 2 8 2h24M9 32V13Q9 9 13 9h19"/></svg><svg class="corner" style="right:22px;bottom:22px;transform:scale(-1)" viewBox="0 0 34 34" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M2 32V8Q2 2 8 2h24M9 32V13Q9 9 13 9h19"/></svg>
<div class="scene">{cv(4,'20vw',lazy=False)}{cv(0,'25vw',lazy=False)}{cv(1,'20vw',lazy=False)}</div><div class="ledge"></div></div>
<nav class="chooser" aria-label="Choose how to enter"><a class="r" href="reader.html">Read</a><a class="l" href="listen.html">Listen</a><a class="w" href="watch.html">Watch</a></nav></div></div></div></section>
<section class="today"><div class="wrap"><div class="slip">{cv(0,'96px',lazy=False)}<div><h2>Today's quiet page</h2><blockquote>"Every afternoon, as they were coming from school, the children used to go and play in the Giant's garden."</blockquote><p class="meta">The Selfish Giant by Oscar Wilde. Four minutes to read.</p></div><div class="acts"><a class="btn" href="reader.html">Read this page</a><a class="link" href="listen.html">Hear it instead</a></div></div></div></section>
<section class="s"><div class="wrap"><div class="sh"><div><h2>On the shelf</h2><p>Tagore in Bengali, Wilde in English, and more arriving each month.</p></div><a class="link" href="library.html">See all 16 titles</a></div><div class="shelf">{shelf}</div></div></section>
<section class="s ways"><div class="wrap"><div class="sh"><div><h2>One story, three ways in</h2><p>Start with your eyes, your ears or the screen. Switch at any moment and keep your place.</p></div></div>
<div class="arches"><div class="arch r"><span class="ic">{ICON['r']}</span><h3>Read</h3><p>Large, calm type with margin notes and your own comfort settings.</p><a class="link" href="reader.html">Open the reader</a></div>
<div class="arch l"><span class="ic">{ICON['l']}</span><h3>Listen</h3><p>Narrated chapters with a sleep timer, for the walk home or the last light of day.</p><a class="link" href="listen.html">Open the listening room</a></div>
<div class="arch w"><span class="ic">{ICON['w']}</span><h3>Watch</h3><p>Illustrated readings with captions, scene by scene.</p><a class="link" href="watch.html">Open the screening room</a></div></div></div></section>
<section class="band"><h2>Make room for another chapter.</h2><p>Create a free account and take any story with you, in Bengali or English, to read, hear or watch.</p><div class="cta"><a class="btn gold" href="#">Start reading free</a><a class="btn line" href="library.html">Browse the library</a></div></section>'''+FOOT
open('index.html','w').write(home)
# ---------- library
lib=head('Library · Earnalism (Concept E)','lib')+f'''
<div class="wrap lib-head"><h1>The Library</h1><p>Sixteen titles today. Find a story by name, author, language or the way you want to enjoy it.</p></div>
<div class="filters"><div class="wrap"><div class="row" role="search"><label class="search"><span class="sr" style="position:absolute;left:-999px">Search titles and authors</span>{SEARCH}<input id="q" type="search" placeholder="Search titles or authors" autocomplete="off"></label>
<div class="seg" role="group" aria-label="Format"><button type="button" data-fmt="all" aria-pressed="true">All</button><button type="button" data-fmt="r" aria-pressed="false"><i class="pip r"></i>Read</button><button type="button" data-fmt="l" aria-pressed="false"><i class="pip l"></i>Listen</button><button type="button" data-fmt="w" aria-pressed="false"><i class="pip w"></i>Watch</button></div>
<div class="seg" role="group" aria-label="Language"><button type="button" data-lang="all" aria-pressed="true">Any language</button><button type="button" data-lang="bn" aria-pressed="false" lang="bn">বাংলা</button><button type="button" data-lang="en" aria-pressed="false">English</button></div>
<button class="more" id="morebtn" type="button" aria-expanded="false" aria-controls="extra">More filters</button><span class="count" id="count" role="status" aria-live="polite"></span></div>
<div class="row" id="extra" hidden style="padding-top:0"><select class="sel" id="author" aria-label="Author"></select><select class="sel" id="sort" aria-label="Sort by"><option value="featured">Featured</option><option value="title">Title A to Z</option><option value="author">Author</option></select></div>
<div class="chips" id="chips"></div></div></div>
<div class="wrap"><div class="grid" id="grid"></div></div>'''+FOOT
open('library.html','w').write(lib)
# ---------- reader
def modes(cur):
    return '<div class="modes" role="navigation" aria-label="Same story, three ways">'+''.join(f'<a class="{k}" href="{h}"{" aria-current=page" if k==cur else ""}>{ICON[k].replace("26","20")}{t}</a>' for k,h,t in [('r','reader.html','Read'),('l','listen.html','Listen'),('w','watch.html','Watch')])+'</div>'
reader=head('The Selfish Giant · Reader (Concept E)','read','reader')+f'''
<div id="reader"><div class="rbar"><div class="wrap"><a class="ibtn" href="library.html" aria-label="Back to library">←</a><div class="t">The Selfish Giant</div><button class="ibtn" id="aa" type="button" aria-expanded="false" aria-controls="ctl" aria-label="Reading comfort">Aa</button></div><div class="prog" role="progressbar" aria-label="Reading progress"><i></i></div></div>
<div class="ctl" id="ctl" role="dialog" aria-label="Reading comfort"><h2>Reading comfort</h2><div class="r2"><button id="smaller" type="button" aria-label="Smaller text">A−</button><button id="larger" type="button" aria-label="Larger text">A+</button><span id="fsv" style="align-self:center;min-width:48px;text-align:right">100%</span></div>
<div class="r2" role="group" aria-label="Page colour"><button type="button" data-theme="paper" aria-pressed="true">Paper</button><button type="button" data-theme="sepia" aria-pressed="false">Sepia</button><button type="button" data-theme="night" aria-pressed="false">Night</button></div></div>
<div class="page"><article><div style="margin-bottom:28px">{modes('r')}</div><h1>The Selfish Giant</h1><p class="by">Oscar Wilde, 1888. About four minutes in this excerpt.</p>
<p class="first">Every afternoon, as they were coming from school, the children used to go and play in the Giant's garden.</p>
<p>It was a large lovely garden, with soft green grass. Here and there over the grass stood beautiful flowers like stars, and there were twelve peach-trees that in the springtime broke out into delicate blossoms of pink and pearl, and in the autumn bore rich fruit. The birds sat on the trees and sang so sweetly that the children used to stop their games in order to listen to them. "How happy we are here!" they cried to each other.</p>
<p>One day the Giant came back. He had been to visit his friend the Cornish ogre, and had stayed with him for seven years. After the seven years were over he had said all that he had to say, for his conversation was limited, and he determined to return to his own castle. When he arrived he saw the children playing in the garden.</p>
<p>"What are you doing here?" he cried in a very gruff voice, and the children ran away.</p>
<p>"My own garden is my own garden," said the Giant; "any one can understand that, and I will allow nobody to play in it but myself." So he built a high wall all round it, and put up a notice-board.</p>
<p class="notice" role="note">TRESPASSERS<br>WILL BE<br>PROSECUTED</p>
<p>He was a very selfish Giant.</p></article>
<aside class="margin" aria-label="Margin note"><b>A note on the text</b>Wilde first published this tale in 1888, in the collection The Happy Prince and Other Tales.</aside></div>
<div class="dock" role="region" aria-label="Listen to this chapter"><span>Prefer to listen? Carry on from 10:12.</span><a class="btn gold" style="min-height:40px;padding:0 16px;background:var(--gold-on);border-color:var(--gold-on);color:var(--binding-deep)" href="listen.html">Listen</a></div></div>
</main><footer></footer></body></html>'''
open('reader.html','w').write(reader)
# ---------- listen
bars=''
listen=head('বিচারক · Listen (Concept E)','listen','dark')+f'''
<section class="room"><div class="wrap"><div style="margin-bottom:36px">{modes('l')}</div><div class="listen"><div class="vinylbook">{cv(10,'(max-width:900px) 70vw,420px',alt='Cover of বিচারক',lazy=False)}</div>
<div><h1 class="bn" lang="bn">বিচারক</h1><p class="au" lang="bn">রবীন্দ্রনাথ ঠাকুর</p><p class="nar">Narration. Sample audio, 38 minutes. <span id="resume"></span></p>
<div class="wave" id="wave" role="slider" tabindex="0" aria-label="Playback position" aria-valuemin="0" aria-valuemax="2300" aria-valuenow="612"></div><div class="times"><span id="cur">10:12</span><span id="rem">−28:08</span></div>
<div class="deck"><button class="rnd" id="back" type="button" aria-label="Back 15 seconds">−15</button><button class="play" id="play" type="button" aria-label="Play"><svg width="34" height="34" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5.2v13.6a1 1 0 0 0 1.5.86l11-6.8a1 1 0 0 0 0-1.72l-11-6.8A1 1 0 0 0 8 5.2z"/></svg></button><button class="rnd" id="fwd" type="button" aria-label="Forward 15 seconds">+15</button></div>
<div class="opts"><button id="speed" type="button" aria-label="Playback speed 1 times">1×</button><button id="sleep" type="button" aria-pressed="false">Sleep timer</button><a href="reader.html">Follow along in text</a></div>
<ol class="chap" id="chap"><li><button type="button"><small>1</small><span>The courtroom at dawn</span><small>9:00</small></button></li><li><button type="button"><small>2</small><span>The long afternoon</span><small>10:40</small></button></li><li><button type="button"><small>3</small><span>What the ring remembered</span><small>9:40</small></button></li><li><button type="button"><small>4</small><span>The verdict</span><small>9:00</small></button></li></ol>
</div></div></div></section>'''+FOOT
open('listen.html','w').write(listen)
# ---------- watch
watch=head('The Selfish Giant · Watch (Concept E)','watch','dark')+f'''
<section class="room"><div class="wrap"><div style="margin-bottom:36px">{modes('w')}</div>
<div class="screen" role="group" aria-label="Video player"><div class="still"><h2>The Selfish Giant</h2>{cv(0,'30vw',alt='',lazy=False)}</div><button class="bigplay" id="bigplay" type="button" aria-label="Play video"><svg width="40" height="40" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5.2v13.6a1 1 0 0 0 1.5.86l11-6.8a1 1 0 0 0 0-1.72l-11-6.8A1 1 0 0 0 8 5.2z"/></svg></button><div class="cc" id="cc" aria-live="off"></div>
<div class="ctrls"><div class="scrub" id="scrub" role="slider" tabindex="0" aria-label="Video position" aria-valuemin="0" aria-valuemax="760" aria-valuenow="214"><i></i><b></b></div><div class="crow"><button id="vplay" type="button" aria-label="Play"><svg width="26" height="26" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5.2v13.6a1 1 0 0 0 1.5.86l11-6.8a1 1 0 0 0 0-1.72l-11-6.8A1 1 0 0 0 8 5.2z"/></svg></button><span><span id="vcur">3:34</span> / <span id="vdur">12:40</span></span><span class="sp"></span><button id="cctog" type="button" aria-pressed="true">CC</button><button id="vspeed" type="button" aria-label="Playback speed">1×</button><button type="button" disabled aria-label="Full screen (not in mock)" style="opacity:.5">⤢</button></div></div></div>
<div class="watchgrid"><div><h1>The Selfish Giant</h1><p style="max-width:56ch;font-size:1.1875rem;margin:14px 0 24px;color:rgba(251,246,236,.9)">An illustrated reading of Oscar Wilde's tale, with captions throughout. Twelve minutes forty.</p><div class="opts" style="justify-content:flex-start"><a href="reader.html">Read along</a><a href="listen.html">Audio only</a><button type="button">Save for later</button></div><p class="mock" style="margin-top:28px">Mock: playback is simulated; no video or audio is loaded.</p></div>
<div><h2 style="font-size:1.75rem;margin-bottom:14px">Scenes</h2><ol class="scenes" id="scenes">
<li><button type="button"><span class="th" style="background-image:url(../shared/covers-opt/c00-320.webp);background-position:50% 18%"></span><span>The garden<small>0:00</small></span></button></li>
<li><button type="button"><span class="th" style="background-image:url(../shared/covers-opt/c00-320.webp);background-position:50% 62%"></span><span>The peach trees<small>2:10</small></span></button></li>
<li><button type="button"><span class="th" style="background-image:url(../shared/covers-opt/c00-320.webp);background-position:20% 90%"></span><span>The Giant returns<small>5:00</small></span></button></li>
<li><button type="button"><span class="th" style="background-image:url(../shared/covers-opt/c00-320.webp);background-position:80% 40%"></span><span>The high wall<small>8:40</small></span></button></li></ol></div></div></div></section>'''+FOOT
open('watch.html','w').write(watch)
print('built')
