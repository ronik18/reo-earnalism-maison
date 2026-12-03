#!/usr/bin/env python3
"""Generates the Concept C pages. Run: python3 build.py  (from this folder)."""
import json, html, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
books = json.load(open('../shared/books.json'))
T = json.load(open('source-texts.json'))
E = html.escape
open('data.js', 'w').write('window.EA_BOOKS=' + json.dumps(books, ensure_ascii=False) + ';')

APAD, SG = 2, 0
BN = 'রবীন্দ্রনাথ ঠাকুর'

def i(key, text):
    return f'<span data-i="{key}">{E(text)}</span>'

def head(active, title):
    nav = [('index.html', 'home', 'Home'), ('library.html', 'library', 'Library'), ('pass.html', 'pass', 'Pass')]
    links = ''.join(f'<a href="{h}"{" aria-current=\"page\"" if h == active else ""}>{i(k, t)}</a>' for h, k, t in nav)
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><link rel="stylesheet" href="../shared/fonts/typography.css"><link rel="preload" as="font" type="font/woff2" crossorigin href="../shared/fonts/dm-sans-latin-standard-normal.woff2"><link rel="preload" as="font" type="font/woff2" crossorigin href="../shared/fonts/cormorant-garamond-latin-wght-normal.woff2"><link rel="preload" as="font" type="font/woff2" crossorigin href="../shared/fonts/noto-serif-bengali-bengali-400-normal.woff2"><link rel="stylesheet" href="style.css"></head><body>
<a class="skip" href="#main">Skip to content</a>
<header class="head"><a class="logo" href="index.html" aria-label="Earnalism, home"><img src="../shared/logo-560.webp" alt="Earnalism" width="145" height="52"></a>
<nav class="nav" aria-label="Primary">{links}</nav>
<div class="tools"><div class="langtoggle" role="group" aria-label="Interface language (prototype)"><button type="button" data-l="en" aria-pressed="true" aria-label="English interface">EN</button><button type="button" data-l="bn" aria-pressed="false" lang="bn" aria-label="বাংলা ইন্টারফেস">বাং</button></div>
<a class="link" href="#" data-signin>{i('signin', 'Sign in')}</a><a class="btn" href="#" data-signin>{i('start', 'Start reading free')}</a></div></header>'''

def foot(extra_script=''):
    return f'''<dialog id="signin" aria-labelledby="sd-t"><h2 id="sd-t">Sign in</h2><p>Prototype only. No account system is connected, so nothing is sent anywhere.</p><div class="btns"><button class="btn" type="button" data-close>Close</button></div></dialog>
<footer class="foot"><div class="wrap"><div class="cols"><div><div class="brand">Earnalism</div><p>Good books. Wider horizons. A Reo Enterprise venture.</p></div>
<div><h2>Library</h2><ul><li><a href="library.html">Explore</a></li></ul></div>
<div><h2>Your account</h2><ul><li><a href="#" data-signin>Start reading free</a></li><li><a href="pass.html">Earnalism Pass</a></li></ul></div>
<div><h2>Help</h2><ul><li><a href="https://theearnalism.com/en/contact/">Contact</a></li><li><a href="https://theearnalism.com/en/privacy/">Privacy</a></li><li><a href="https://theearnalism.com/en/terms/">Terms</a></li></ul></div></div>
<p class="base">Earnalism · Free access in India · A Reo Enterprise Venture<br>Concept C is a design prototype. The Bengali interface labels are unreviewed and need a native speaker. Buttons that would sign in or buy are not connected to any Earnalism service.</p></div></footer>
<script src="data.js"></script><script src="app.js"></script></body></html>'''

def card(b, idx_link=True, tag=''):
    href = 'book.html' if b['id'] == APAD else 'book-en.html' if b['id'] == SG else f'book.html?id={b["id"]}'
    lang = b['lang']
    t = f'<span class="t" lang="{lang}">{E(b["title"])}</span>'
    a = f'<span class="a" lang="{lang}">{E(b["author"])}</span>'
    g = '<span class="tag">Read · Listen</span>' if 'Listen' in b['format'] else ''
    return f'<a class="bookcard" href="{href}"><img src="../shared/{b["cover"]}" alt="Cover of {E(b["title"])}" width="320" height="480">{t}{a}{g}</a>'

# ───────── home ─────────
def home():
    apad = books[APAD]
    stag = ''.join(f'<li>{card(b)}</li>' for b in books[:10])
    ex = T['apad'][0].split('।')
    excerpt = ex[0] + '।' + ex[1] + '।'
    return head('index.html', 'Earnalism · Concept C') + f'''
<main id="main">
<section class="wrap hero" aria-labelledby="h1">
 <div><p class="eyebrow">The Earnalism reading room</p>
 <h1 id="h1">{i('h1', 'Carry a world of stories into your day.')}</h1>
 <p class="lede">Read Bengali and English classics, listen as they are told aloud, and learn through short video series — on the page, in your ears, or on screen.</p>
 <div class="acts"><a class="btn" href="#" data-signin>{i('start', 'Start reading free')}</a><a class="btn ghost" href="library.html">Explore the library</a></div>
 <nav class="strip" aria-label="Bengali editions">{''.join(f'<a lang="bn" href="{"book.html" if b["id"]==APAD else "book.html?id="+str(b["id"])}">{E(b["title"])}</a>' for b in [books[2],books[1],books[3],books[11],books[7]])}</nav>
 <p class="where proto">Open in India, the United States, the United Kingdom, Singapore, the Philippines and Thailand.</p></div>
 <figure><a href="book.html"><img src="../shared/{apad['cover']}" alt="Cover of আপদ by রবীন্দ্রনাথ ঠাকুর" width="320" height="480" fetchpriority="high"></a>
 <figcaption><span class="eyebrow">{i('today', 'Today’s reading')}</span><b lang="bn">আপদ</b></figcaption></figure>
</section>

<section class="wrap excerpt" aria-labelledby="ex-h"><div class="sheet"><div class="margin"><span class="num" lang="bn" aria-hidden="true">১</span><h2 id="ex-h" class="eyebrow" style="font-size:.75rem">Now on the shelf</h2>
<dl style="margin-top:20px;display:grid;gap:12px"><div><dt class="eyebrow">Reading time</dt><dd style="margin:0">23 min · 1 part</dd></div><div><dt class="eyebrow">Edition language</dt><dd style="margin:0" lang="bn">বাংলা</dd></div></dl></div>
<div class="main"><blockquote lang="bn">{E(excerpt)}</blockquote>
<p class="soft" style="margin:20px 0 0;max-width:34rem;font-size:1.0625rem" lang="bn">ঝড়ের রাতে নদী থেকে তুলে আনা এক অনাথ কিশোর কীভাবে এক নিঃসন্তান সংসারে আপদ থেকে আপন হয়ে ওঠে।</p>
<div class="acts"><a class="btn" href="reader.html">{i('preview', 'Read the free preview')}</a></div></div></div></section>

<section class="wrap shelf" aria-labelledby="sh-h"><div class="shelf-head"><div><p class="eyebrow">On the shelf</p><h2 id="sh-h">Find your next chapter.</h2><div class="orn" aria-hidden="true"><i></i></div><p class="soft" style="margin:8px 0 0">Every edition is prepared and checked before it goes on the shelf.</p></div><a class="btn ghost" href="library.html">{i('seeall', 'See all')}&nbsp;16</a></div>
<ul class="stagger">{stag}</ul></section>

<section class="wrap ways" aria-labelledby="w-h"><div class="sheet"><div class="margin"><span class="num" lang="bn" aria-hidden="true">২</span><h2 id="w-h" class="eyebrow" style="font-size:.75rem">A library within reach</h2></div>
<div class="main" style="padding-top:8px"><ol>
<li><div class="v" lang="bn"><small lang="en">Read</small>পড়ুন</div><p>Pages that turn like paper, with highlights, notes and bookmarks that follow you.</p><a href="book.html">{i('classic', 'Open a classic')}</a></li>
<li><div class="v" lang="bn"><small lang="en">Listen</small>শুনুন</div><p>Stories told aloud, chapter by chapter, with speed control and a sleep timer.</p><a href="library.html?format=listen">Enter the listening room</a></li>
<li><div class="v" lang="bn"><small lang="en">Learn</small>শিখুন</div><p>Knowledge series of short video lessons with subtitles, notes and a quick check.</p><span class="proto">Series are not part of this prototype.</span></li>
</ol></div></div></section>

<section class="band-teal on-dark" aria-labelledby="b-h"><div class="wrap cols"><div><p class="eyebrow">Your reading room</p><h2 id="b-h">Make room for another chapter.</h2></div>
<div><p style="margin:0 0 20px;font-size:1.125rem">Create a free account to keep your place, save highlights and pick up any story on any device.</p><ul><li>No payment card, no subscription</li><li>Your place saved across page and voice</li><li>Highlights, notes and lists in your Vault</li></ul>
<a class="btn" href="#" data-signin>{i('start', 'Start reading free')}</a> <a class="btn ghost" href="library.html">Explore the library first</a></div></div></section>
</main>''' + foot()

# ───────── library ─────────
def library():
    bn = [b for b in books if b['lang'] == 'bn']; en = [b for b in books if b['lang'] == 'en']
    def li(b):
        fmt = 'read listen' if 'Listen' in b['format'] else 'read'
        return f'<li data-title="{E(b["title"])}" data-author="{E(b["author"])}" data-lang="{b["lang"]}" data-fmt="{fmt}">{card(b)}</li>'
    authors = sorted({b['author'] for b in books})
    aopts = ''.join(f'<option value="{E(a)}">{E(a)}</option>' for a in authors)
    return head('library.html', 'Library · Concept C') + f'''
<main id="main" class="wrap"><div class="sheet lib" style="min-height:0"><div class="margin"><span class="num" lang="bn" aria-hidden="true">১৬</span><p style="margin:0">Search and three facets. The other filters are folded away so the books come first.</p></div>
<div class="main"><div class="lib-head" style="padding-top:0"><p class="eyebrow">Explore</p><h1>{i('library', 'Library')}</h1><div class="orn" aria-hidden="true"><i></i></div></div>
<form class="finder" role="search" aria-label="Find a book" onsubmit="return false">
<div><label for="q">Title, creator or topic</label><input id="q" type="search" autocomplete="off"></div>
<div><label for="lg">{i('lang', 'Content language')}</label><select id="lg"><option value="">All languages</option><option value="bn" lang="bn">বাংলা</option><option value="en">English</option></select></div>
<div><label for="fm">{i('format', 'Format')}</label><select id="fm"><option value="">All</option><option value="read">Read</option><option value="listen">Listen</option></select></div>
<div><label for="au">{i('author', 'Author')}</label><select id="au"><option value="">All</option>{aopts}</select></div></form>
<details class="more"><summary>{i('more', 'More filters')}</summary><p class="proto" style="margin:4px 0 0">Layout only in this prototype: these do not filter.</p><div class="grid">
<div><label for="m1">House</label><select id="m1"><option>All</option><option>Classics</option><option>Golpo Stories</option><option>Learn</option><option>Interview preparation</option><option>Series</option><option>Collections</option></select></div>
<div><label for="m2">Level</label><select id="m2"><option>All</option></select></div>
<div><label for="m3">Topic</label><input id="m3" type="text"></div>
<div><label for="m4">Access</label><select id="m4"><option>All</option></select></div>
<div><label for="m5">Minimum duration (minutes)</label><input id="m5" type="number" inputmode="numeric"></div>
<div><label for="m6">Maximum duration (minutes)</label><input id="m6" type="number" inputmode="numeric"></div>
<div><label for="m7">Published within (days)</label><input id="m7" type="number" inputmode="numeric"></div></div></details>
<p class="count" id="count" role="status" aria-live="polite">16 editions shown</p>
<div id="library"><section class="group" data-lang="bn" aria-labelledby="g-bn"><h2 id="g-bn"><span lang="bn">বাংলা</span> <small>Bengali editions · <span class="gn">14</span></small></h2><ul class="cat">{''.join(li(b) for b in bn)}</ul></section>
<section class="group" data-lang="en" aria-labelledby="g-en"><h2 id="g-en">English <small>English editions · <span class="gn">2</span></small></h2><ul class="cat">{''.join(li(b) for b in en)}</ul></section></div>
<p class="empty" id="empty" hidden>No edition matches. Clear a filter to see the shelf.</p></div></div></main>''' + foot()

# ───────── book pages ─────────
def book(b, is_bn):
    lang = b['lang']
    if is_bn:
        blurb = 'ঝড়ের রাতে নদী থেকে তুলে আনা এক অনাথ কিশোর কীভাবে এক নিঃসন্তান সংসারে আপদ থেকে আপন হয়ে ওঠে।'
        dur, rd, other = '23 min · 1 part', 'reader.html', '<a class="link" style="display:block;padding:10px 0" href="book-en.html">Also on the shelf: <span lang="en">The Selfish Giant</span> (English)</a>'
        lng = '<span lang="bn">বাংলা</span>'
    else:
        blurb = 'A giant discovers how kindness brings spring back to his garden.'
        dur, rd, other = '10 min · 1 part', 'reader-en.html', '<a class="link" style="display:block;padding:10px 0" href="book.html">Also on the shelf: <span lang="bn">আপদ</span> (বাংলা)</a>'
        lng = 'English'
    return head('library.html', f'{b["title"]} · Concept C') + f'''
<main id="main"><p class="wrap" style="margin:16px auto 0"><a class="link" style="padding-left:0" href="library.html">← {i('library', 'Library')}</a></p>
<article id="book" data-id="{b['id']}" class="spread">
<div class="verso"><img id="bk-img" src="../shared/{b['cover']}" alt="Cover of {E(b['title'])}" width="320" height="480"><p class="folio" style="margin:0">Earnalism edition</p></div>
<div class="recto"><p class="eyebrow">Earnalism edition</p><h1 id="bk-title" lang="{lang}">{E(b['title'])}</h1><p class="by" id="bk-by" lang="{lang}">{E(b['author'])}</p>
<p class="blurb" id="bk-blurb" lang="{lang}">{E(blurb)}</p>
<dl class="facts" id="bk-facts"><dt>Reading time</dt><dd>{dur}</dd><dt>Edition language</dt><dd>{lng}</dd></dl>
<div class="acts only-detail"><a class="btn" href="{rd}">{i('preview', 'Read the free preview')}</a><span class="proto">Sign in to sync your place and notes.</span></div>
<p class="proto only-detail" style="margin:20px 0 0">Changing the interface language keeps this edition and your reading place.</p>
<p class="only-detail" style="margin:16px 0 0">{other}</p></div></article></main>''' + foot()

# ───────── reader ─────────
def reader(is_bn):
    lang = 'bn' if is_bn else 'en'
    paras = T['apad'] if is_bn else T['sg']
    title = 'আপদ' if is_bn else 'The Selfish Giant'
    author = BN if is_bn else 'Oscar Wilde'
    body = []
    k = 0
    while k < len(paras):
        if not is_bn and paras[k] == 'TRESPASSERS':
            body.append('<div class="para"><div class="notice" role="note" lang="en">TRESPASSERS<br>WILL BE<br>PROSECUTED</div></div>'); k += 3; continue
        body.append(f'<div class="para"><p>{E(paras[k])}</p></div>'); k += 1
    leads = [('1.75', 'Snug'), ('1.95', 'Open'), ('2.15', 'Airy')] if is_bn else [('1.55', 'Snug'), ('1.7', 'Open'), ('1.9', 'Airy')]
    lead0 = leads[1][0]
    left = '16 minutes left to read' if is_bn else '7 minutes left to read'
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)} · Reader · Concept C</title><link rel="stylesheet" href="../shared/fonts/typography.css"><link rel="preload" as="font" type="font/woff2" crossorigin href="../shared/fonts/dm-sans-latin-standard-normal.woff2">{'<link rel="preload" as="font" type="font/woff2" crossorigin href="../shared/fonts/noto-serif-bengali-bengali-400-normal.woff2">' if is_bn else '<link rel="preload" as="font" type="font/woff2" crossorigin href="../shared/fonts/source-serif-4-latin-standard-normal.woff2">'}<link rel="stylesheet" href="style.css"></head><body>
<a class="skip" href="#main">Skip to content</a>
<header class="rbar"><a class="back" href="{'book.html' if is_bn else 'book-en.html'}">← {i('back', 'Back')}</a><h1 class="ttl" lang="{lang}">{E(title)}</h1>
<details class="comfort"><summary>Reading comfort</summary><div class="cpanel ctl" role="group" aria-label="Reading comfort"><div class="row"><span class="lbl">Text size</span><div class="grp"><button type="button" id="minus" aria-label="Smaller text">A−</button><button type="button" id="plus" aria-label="Larger text">A+</button></div><span id="sz" class="proto" style="min-width:48px" aria-live="polite">22 px</span></div>
<div class="row"><span class="lbl" id="ls-l">Line spacing</span><div class="grp" role="group" aria-labelledby="ls-l">{''.join(f'<button type="button" data-lead="{v}" aria-pressed="false">{n}</button>' for v, n in leads)}</div></div>
<div class="row"><span class="lbl" id="th-l">Theme</span><div class="grp" role="group" aria-labelledby="th-l"><button type="button" data-theme-btn="parchment" aria-pressed="true">Parchment</button><button type="button" data-theme-btn="white" aria-pressed="false">White</button><button type="button" data-theme-btn="lamp" aria-pressed="false">Lamp</button></div></div></div></details>
<div class="prog" aria-hidden="true"><i></i></div></header>
<main id="main"><div id="reader" class="reader" data-lang="{lang}" data-lead0="{lead0}" data-theme="parchment">
<div class="rframe"><aside class="rside" aria-label="About this reading"><b lang="{lang}">{E(title)}</b><span lang="{lang}">{E(author)}</span>
<p style="margin:12px 0">{'23' if is_bn else '10'} min · free preview<br>Read so far: <span id="pct">0%</span></p>
<details class="nd"><summary>Margin note</summary><div class="nform"><label for="nsel" class="vh">Paragraph</label><select id="nsel" style="min-height:44px;width:100%;border:1px solid var(--line);background:var(--paper-3);color:var(--ink);padding:0 8px"></select>
<label for="ntext" class="vh">Note text</label><textarea id="ntext" placeholder="Write a note for this paragraph"></textarea><button class="btn" type="button" id="nadd">Pin note</button>
<span class="proto">Prototype: notes stay on this page only and are lost on reload.</span></div></details><script>if(innerWidth>1100){{var n=document.currentScript.previousElementSibling;if(n&&n.classList.contains('nd'))n.setAttribute('open','')}}</script></aside>
<article class="rtext" lang="{lang}" aria-label="{E(title)}">{''.join(body)}</article><div class="rcol3"><p class="proto mhint">Margin: a note you pin appears beside its paragraph.</p></div></div>
<section class="gate" aria-labelledby="gt"><h2 id="gt" lang="en">You have reached the end of the free preview.</h2>
<p>Sign in free to finish <span lang="{lang}">{E(title)}</span> — your place is kept</p><p class="left">{left}</p><a class="btn" href="#" data-signin>Sign in free</a></section></div></main>''' + foot()

# ───────── pass ─────────
def passpage():
    rows = [('Reading', 'Reading stays free.'), ('The Pass', 'The Pass adds Play story (audio).'),
            ('Availability', 'The Pass is not on sale in your country right now.'),
            ('Prepaid time', 'Existing prepaid reading time is not converted into a subscription.')]
    led = ''.join(f'<li><span class="k">{k}</span><span class="v">{v}</span></li>' for k, v in rows)
    return head('pass.html', 'Earnalism Pass · Concept C') + f'''
<main id="main" class="wrap statement"><p class="eyebrow">Earnalism Pass</p><h1>Make room for possibility.</h1><div class="orn" aria-hidden="true"><i></i></div>
<p class="intro">Choose from the available ways to read, listen and learn. Every offer shows its own terms.</p>
<ul class="ledger">{led}</ul>
<p class="proto" style="margin:20px 0 0">Wording is taken from the production Pass page. The availability line there depends on the visitor’s country; no prices or offers are shown here.</p>
<p style="margin-top:32px"><a class="btn" href="library.html">Browse the library</a></p></main>''' + foot()

pages = {'index.html': home(), 'library.html': library(), 'book.html': book(books[APAD], True), 'book-en.html': book(books[SG], False),
         'reader.html': reader(True), 'reader-en.html': reader(False), 'pass.html': passpage()}
for n, h in pages.items():
    open(n, 'w').write(h)
print('built', ', '.join(pages))
