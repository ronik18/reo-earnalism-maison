#!/usr/bin/env python3
"""Generates the Concept A pages. Run from anywhere: python3 build.py
Inputs: ../shared/books.json, ../shared/covers/*.jpg (real catalogue covers), preview text pulled from the
production free-preview pages on 2026-12-02 (stored in texts.json next to this file).
Spine colours are derived from the real cover images (average colour, darkened until ivory text passes 5.6:1)."""
import json, html, os, colorsys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.join(HERE, '..', 'shared')
books = json.load(open(os.path.join(SHARED, 'books.json')))
texts = json.load(open(os.path.join(HERE, 'texts.json')))
esc = html.escape

def lum(rgb):
    def f(c):
        c /= 255
        return c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4
    r, g, b = rgb
    return .2126 * f(r) + .7152 * f(g) + .0722 * f(b)
def contrast(a, b):
    la, lb = lum(a), lum(b)
    if la < lb: la, lb = lb, la
    return (la + .05) / (lb + .05)
IVORY = (0xF6, 0xF0, 0xE2)

os.makedirs(os.path.join(HERE, 'thumbs'), exist_ok=True)
os.makedirs(os.path.join(HERE, 'covers160'), exist_ok=True)
for b in books:
    full = Image.open(os.path.join(SHARED, b['cover'])).convert('RGB')
    full.crop((40, 60, 280, 300)).resize((72, 72), Image.LANCZOS).save(os.path.join(HERE, 'thumbs', 'c%02d.jpg' % b['id']), quality=82)
    full.resize((160, 240), Image.LANCZOS).save(os.path.join(HERE, 'covers160', 'c%02d.jpg' % b['id']), quality=80)
    im = full.resize((32, 48))
    px = list(im.getdata())
    px.sort(key=lambda p: -(colorsys.rgb_to_hsv(*[v / 255 for v in p])[1] * colorsys.rgb_to_hsv(*[v / 255 for v in p])[2]))
    px = px[:len(px) // 4]; n = len(px)  # most saturated quarter of the cover gives the spine its hue
    c = [sum(p[i] for p in px) / n for i in range(3)]
    k = 1.0
    while contrast(tuple(int(x * k) for x in c), IVORY) < 5.6: k *= .96
    b['spine'] = '#%02x%02x%02x' % tuple(int(x * k) for x in c)
    b['h'] = 310 + (b['id'] * 37) % 80
    b['w'] = 56 + (b['id'] * 13) % 12
    b['off'] = (b['id'] * 29) % 22
    b['bn'] = b['lang'] == 'bn'
    b['listen'] = 'Listen' in b['format']

DESC = {0: 'A giant discovers how kindness brings spring back to his garden.',
        1: 'ঘরছাড়া কিশোর তারাপদ — স্নেহের বাঁধনেও যাকে বাঁধা যায় না, বর্ষার রাতে যে আবার পথের ডাকে বেরিয়ে পড়ে।'}
META = {0: ('10 min · 1 part', 'English'), 1: ('37 min · 1 part', 'বাংলা')}
READER = {0: 'reader.html', 1: 'reader-bn.html'}
data_js = 'window.BOOKS=' + json.dumps(
    [{k: b[k] for k in ('id', 'title', 'author', 'lang', 'cover', 'format', 'spine', 'h', 'w', 'off')} for b in books],
    ensure_ascii=False) + ';window.DESC=' + json.dumps(DESC, ensure_ascii=False) + ';window.META=' + json.dumps(META, ensure_ascii=False) + ';window.READER=' + json.dumps(READER) + ';'
open(os.path.join(HERE, 'data.js'), 'w').write(data_js)

def head(title, extra='', cls=''):
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="Concept A design prototype for Earnalism. Not connected to any Earnalism service.">
<link rel="icon" href="data:,"><script>document.documentElement.classList.add('js')</script>
<link rel="preload" href="../shared/fonts/cormorant-garamond-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="../shared/fonts/dm-sans-latin-standard-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="../shared/fonts/typography.css"><link rel="stylesheet" href="style.css">{extra}
</head><body class="{cls}"><a class="skip" href="#main">Skip to content</a>
'''

NAV = [('index.html', 'Home'), ('library.html', 'Library'), ('pass.html', 'Pass')]
def header(cur):
    items = ''.join(f'<li><a href="{h}"{" aria-current=\"page\"" if h == cur else ""}>{t}</a></li>' for h, t in NAV)
    items += '<li><a href="#" data-proto>Sign in</a></li>'
    return f'''<header class="top dark"><div class="wrap bar">
<a class="plate" href="index.html" aria-label="Earnalism, home"><img src="../shared/logo-560.webp" alt="Earnalism" width="132" height="47"></a>
<button class="menu-btn" type="button" aria-expanded="false" aria-controls="nav">Menu</button>
<nav id="nav" aria-label="Primary"><ul>{items}</ul></nav></div></header>
'''

def footer():
    return '''<footer class="foot dark"><div class="wrap">
<div class="foot-grid"><div><p class="foot-mark">Earnalism</p><p class="foot-line">Good books. Wider horizons. A Reo Enterprise venture.</p></div>
<ul class="foot-links"><li><a href="library.html">Library</a></li><li><a href="pass.html">Earnalism Pass</a></li><li><a href="#" data-proto>Contact</a></li><li><a href="#" data-proto>Privacy</a></li><li><a href="#" data-proto>Terms</a></li></ul></div>
<p class="foot-small">Earnalism · Free access in India · A Reo Enterprise Venture</p>
<p class="foot-small proto-note">Concept A is a design prototype. Buttons that would sign in, subscribe or open other services are not connected to any Earnalism service.</p>
</div></footer>
<dialog id="proto" aria-labelledby="proto-h"><h2 id="proto-h">Prototype</h2><p>This link is not part of the Concept A prototype. Nothing is sent anywhere and no account is created.</p><button class="btn btn-primary" type="button" id="protoClose">Close</button></dialog>
<script src="data.js"></script><script src="app.js"></script>
'''

def spine(b):
    lang = 'bn' if b['bn'] else 'en'
    return (f'<li style="--c:{b["spine"]};--h:{b["h"]}px;--g:{b["w"]/60:.2f};--off:{b["off"]}px"><a href="book.html?id={b["id"]}" data-i="{b["id"]}">'
            f'<img class="thumb" src="thumbs/c{b["id"]:02d}.jpg" alt="" width="36" height="36" loading="lazy">'
            f'<span class="st" lang="{lang}">{esc(b["title"])}</span><span class="sa" lang="{"bn" if b["bn"] else "en"}">{esc(b["author"])}</span></a></li>')

sg = texts['en']; bn = texts['bn']

# ---------------------------------------------------------------- index
def page_index():
    wall = ''.join(spine(b) for b in books)
    return head('Earnalism · Read, listen and learn (Concept A)') + header('index.html') + f'''<main id="main">
<section class="hall dark" aria-labelledby="h1">
<div class="wrap">
<div class="hall-top"><div class="hall-copy"><p class="eyebrow">The Earnalism reading room</p>
<h1 id="h1">Carry a world of stories into your day.</h1>
<p class="lead">Read Bengali and English classics, listen as they are told aloud, and learn through short video series — on the page, in your ears, or on screen.</p>
<div class="cta"><a class="btn btn-light" href="#" data-proto>Start reading free</a><a class="link" href="library.html">Explore the library</a></div>
<p class="fine">Open in India, the United States, the United Kingdom, Singapore, the Philippines and Thailand.</p></div>
<figure class="pull" aria-live="polite"><a class="pull-cover" id="pullL" href="book.html?id=0" tabindex="-1" aria-hidden="true"><img id="pullImg" src="../shared/covers/c00.jpg" alt="" width="320" height="480" fetchpriority="high"></a>
<figcaption><p class="eyebrow">Now on the shelf</p><p class="pull-t" id="pullT" lang="en">The Selfish Giant</p><p class="pull-a" id="pullA">Oscar Wilde</p><a class="link" id="pullLink" href="book.html?id=0">Open this edition</a></figcaption></figure></div>
<div class="wall"><p class="wall-cap" id="wall-h">On the shelf · 16 editions. Choose a spine.</p>
<ul class="spines" aria-labelledby="wall-h">{wall}</ul><div class="plank" aria-hidden="true"></div></div>
</div></section>

<section class="essay" aria-labelledby="essay-h"><div class="wrap essay-grid">
<aside class="margin"><p class="eyebrow">Two ways to begin</p><p>A page opens like this. Keep going from exactly here.</p></aside>
<div class="essay-main"><h2 id="essay-h">Five spare minutes? Read a page, not a feed.</h2>
<div class="two">
<article class="ex" lang="en"><p class="ex-t">The Selfish Giant <span>Oscar Wilde</span></p><p class="dropcap">Every afternoon, as they were coming from school, the children used to go and play in the Giant’s garden.</p><p>It was a large lovely garden, with soft green grass. Here and there over the grass stood beautiful flowers like stars&hellip;</p><a class="link" href="reader.html">Read the free preview</a></article>
<article class="ex" lang="bn"><p class="ex-t">অতিথি <span>রবীন্দ্রনাথ ঠাকুর</span></p><p class="bn-lead">{esc(bn[1])}</p><a class="link" href="reader-bn.html" lang="en">Read the free preview</a></article>
</div></div></div></section>

<section class="doors dark-walnut" aria-labelledby="doors-h"><div class="wrap">
<h2 id="doors-h" class="doors-h">Three ways in</h2>
<ol class="arches">
<li><div class="arch"><span class="num" aria-hidden="true">I</span><h3>Read</h3><p>Pages that turn like paper, with highlights, notes and bookmarks that follow you.</p><a class="link" href="library.html">Open a classic</a></div></li>
<li><div class="arch"><span class="num" aria-hidden="true">II</span><h3>Listen</h3><p>Stories told aloud, chapter by chapter, with speed control and a sleep timer.</p><p class="not">Audio is not part of this prototype.</p></div></li>
<li><div class="arch"><span class="num" aria-hidden="true">III</span><h3>Learn</h3><p>Knowledge series of short video lessons with notes, subtitles and a quick check.</p><p class="not">Series are not part of this prototype.</p></div></li>
</ol></div></section>

<section class="invite dark" aria-labelledby="inv-h"><div class="wrap"><div class="plate-frame">
<div><p class="eyebrow">Your reading room</p><h2 id="inv-h">Make room for another chapter.</h2>
<p class="lead">Create a free account to keep your place, save highlights and pick up any story on any device.</p></div>
<div><ul class="ticks"><li>No payment card, no subscription</li><li>Your place saved across page and voice</li><li>Highlights, notes and lists in your Vault</li></ul>
<div class="cta"><a class="btn btn-light" href="#" data-proto>Start reading free</a><a class="link" href="library.html">Explore the library first</a></div></div>
</div></div></section>
</main>
''' + footer() + '</body></html>'

# ---------------------------------------------------------------- library
def shelves_html():
    out = ''
    for code, name in (('bn', 'Bengali'), ('en', 'English')):
        lst = [b for b in books if b['lang'] == code]
        items = ''.join(
            f'<li><a href="book.html?id={b["id"]}"><img src="../shared/{b["cover"]}" srcset="covers160/c{b["id"]:02d}.jpg 160w, ../shared/{b["cover"]} 320w" sizes="(max-width:560px) 45vw, 224px" alt="" width="320" height="480"{"" if n < 4 else " loading=lazy"}><span class="pl" aria-hidden="true"></span><span class="t" lang="{code}">{esc(b["title"])}</span><span class="a" lang="{code}">{esc(b["author"])}</span>{"<span class=f>Read and listen</span>" if b["listen"] else ""}</a></li>'
            for n, b in enumerate(lst))
        out += f'<section aria-labelledby="sh-{code}"><div class="shelf-h"><h2 id="sh-{code}">{name}</h2><span>{len(lst)} editions</span></div><ul class="books">{items}</ul></section>'
    return out

def page_library():
    return head('Library · Earnalism (Concept A)') + header('library.html') + '''<main id="main">
<section class="lib-head"><div class="wrap"><p class="eyebrow">The catalogue</p><h1>Find a familiar voice.</h1></div></section>
<section class="lib-desk"><div class="wrap">
<form class="card" id="finder" role="search" aria-label="Search the library" onsubmit="return false">
<div class="card-top"><label for="q">Title, creator or topic</label><input id="q" name="q" type="search" autocomplete="off"></div>
<div class="facets">
<fieldset><legend>Content language</legend><div class="seg"><input type="radio" name="lang" id="l-all" value="" checked><label for="l-all">All</label><input type="radio" name="lang" id="l-bn" value="bn"><label for="l-bn">Bengali</label><input type="radio" name="lang" id="l-en" value="en"><label for="l-en">English</label></div></fieldset>
<fieldset><legend>Format</legend><div class="seg"><input type="radio" name="fmt" id="f-all" value="" checked><label for="f-all">All</label><input type="radio" name="fmt" id="f-read" value="Read"><label for="f-read">Read</label><input type="radio" name="fmt" id="f-listen" value="Listen"><label for="f-listen">Read and listen</label></div></fieldset>
<fieldset><legend>Author</legend><div class="seg"><input type="radio" name="auth" id="a-all" value="" checked><label for="a-all">All</label><input type="radio" name="auth" id="a-rt" value="রবীন্দ্রনাথ ঠাকুর|Rabindranath Tagore"><label for="a-rt">Tagore</label><input type="radio" name="auth" id="a-ow" value="Oscar Wilde"><label for="a-ow">Wilde</label></div></fieldset>
</div>
<details class="more"><summary>More filters</summary>
<p class="fine">Layout only in this prototype: these do not filter the shelf.</p>
<div class="more-grid">
<div><label for="m-house">House</label><select id="m-house"><option>All</option><option>Classics</option><option>Golpo Stories</option><option>Learn</option><option>Interview preparation</option><option>Series</option><option>Collections</option></select></div>
<div><label for="m-level">Level</label><select id="m-level"><option>All</option></select></div>
<div><label for="m-min">Minimum duration (minutes)</label><input id="m-min" type="number" inputmode="numeric" min="0"></div>
<div><label for="m-max">Maximum duration (minutes)</label><input id="m-max" type="number" inputmode="numeric" min="0"></div>
<div><label for="m-topic">Topic</label><input id="m-topic" type="text"></div>
<div><label for="m-pub">Published within (days)</label><input id="m-pub" type="number" inputmode="numeric" min="0"></div>
</div></details>
<div class="card-foot"><button class="btn btn-ghost" type="button" id="clear">Clear filters</button><p id="count" role="status" aria-live="polite">16 editions</p><span class="hole" aria-hidden="true"></span></div>
</form>
<div id="shelves">@@SHELVES@@</div>
<p id="empty" class="empty" hidden>No editions match these filters. <button class="link btnlink" type="button" id="clear2">Clear filters</button></p>
</div></section></main>
''' + footer() + '</body></html>'

# ---------------------------------------------------------------- book
def page_book():
    return head('Book · Earnalism (Concept A)') + header('library.html') + f'''<main id="main">
<div class="wrap crumbs"><a class="link" href="library.html">← The library</a></div>
<section class="title-grid"><div class="wrap tg">
<div class="cover-col"><img id="bCover" src="../shared/covers/c00.jpg" alt="Cover of The Selfish Giant" width="320" height="480"></div>
<div class="info"><p class="eyebrow">Earnalism edition</p><h1 id="bTitle" lang="en">The Selfish Giant</h1><p class="by" id="bBy">Oscar Wilde</p>
<p class="blurb" id="bDesc">{esc(DESC[0])}</p>
<dl class="facts"><div><dt>Length</dt><dd id="bLen">10 min · 1 part</dd></div><div><dt>Edition language</dt><dd id="bLang">English</dd></div></dl>
<div class="cta"><a class="btn btn-primary" id="bRead" href="reader.html">Read the free preview</a></div>
<p class="fine" id="bNote">Sign in to sync your place and notes.</p></div>
</div></section>
<section class="first-page" id="first" aria-labelledby="fp-h"><div class="wrap fp">
<div class="margin"><p class="eyebrow" id="fp-h">From the first page</p></div>
<div class="fp-text" lang="en"><p class="dropcap">Every afternoon, as they were coming from school, the children used to go and play in the Giant’s garden.</p>
<p>It was a large lovely garden, with soft green grass. Here and there over the grass stood beautiful flowers like stars, and there were twelve peach-trees that in the spring-time broke out into delicate blossoms of pink and pearl, and in the autumn bore rich fruit.</p>
<a class="link" href="reader.html">Continue reading</a></div></div></section>
<section class="more-shelf" aria-labelledby="ms-h"><div class="wrap"><h2 id="ms-h">Elsewhere on the shelf</h2><ul class="mini" id="mini"></ul></div></section>
</main>
''' + footer() + '</body></html>'

# ---------------------------------------------------------------- reader
def reader_body(lang):
    if lang == 'en':
        paras = sg[:-4] if sg[-1] == 'Sign in free' else sg
        out = []; i = 0
        while i < len(paras):
            p = paras[i]
            if p.strip().upper() == 'TRESPASSERS':
                out.append('<div class="notice" role="note"><p>TRESPASSERS</p><p>WILL BE</p><p>PROSECUTED</p></div>'); i += 3; continue
            if i == 0: out.append(f'<p class="dropcap">{esc(p[0] + p[1:].lower() if p.startswith("EVERY") else p)}</p>')
            else: out.append(f'<p>{esc(p)}</p>')
            i += 1
        return '\n'.join(out)
    out = []
    for p in bn[:-4]:
        if p.endswith('পরিচ্ছেদ।') and len(p) < 30: out.append(f'<h2 class="chap" lang="bn">{esc(p)}</h2>')
        else: out.append(f'<p lang="bn">{esc(p)}</p>')
    return '\n'.join(out)

def page_reader(lang):
    en = lang == 'en'
    title = 'The Selfish Giant' if en else 'অতিথি'
    by = 'Oscar Wilde' if en else 'রবীন্দ্রনাথ ঠাকুর'
    left = '7 minutes left to read' if en else '28 minutes left to read'
    book = 'book.html?id=0' if en else 'book.html?id=1'
    return head(f'{title} · Reading room · Earnalism (Concept A)', cls='reading') + f'''<header class="rbar dark"><div class="wrap rbar-in">
<a class="back" href="{book}"><span aria-hidden="true">←</span> <span class="back-t" lang="{'en' if en else 'bn'}">{esc(title)}</span></a>
<button class="btn btn-ghost-light" type="button" id="comfortBtn" aria-expanded="false" aria-controls="comfort">Reading comfort</button>
<div class="progress" aria-hidden="true"><span id="bar"></span></div></div>
<div class="wrap"><div class="comfort" id="comfort" hidden>
<div class="ctl"><span class="ctl-l" id="sz-l">Text size</span><div class="row" role="group" aria-labelledby="sz-l"><button type="button" class="btn btn-ghost-light sq" id="smaller" aria-label="Smaller text">A−</button><output id="szOut" aria-live="polite">20 px</output><button type="button" class="btn btn-ghost-light sq" id="larger" aria-label="Larger text">A+</button></div></div>
<fieldset class="ctl"><legend class="ctl-l">Line spacing</legend><div class="row seg2"><input type="radio" name="lh" id="lh1" value="snug"><label for="lh1">Snug</label><input type="radio" name="lh" id="lh2" value="regular" checked><label for="lh2">Regular</label><input type="radio" name="lh" id="lh3" value="open"><label for="lh3">Open</label></div></fieldset>
<fieldset class="ctl"><legend class="ctl-l">Page</legend><div class="row seg2"><input type="radio" name="theme" id="t1" value="lamp" checked><label for="t1">Lamp</label><input type="radio" name="theme" id="t2" value="day"><label for="t2">Daylight</label><input type="radio" name="theme" id="t3" value="night"><label for="t3">Night</label></div></fieldset>
</div></div></header>
<main id="main" class="room" data-lang="{lang}"><article class="page" lang="{lang if not en else 'en'}">
<p class="byline">{esc(by)} · Free preview</p><h1 lang="{'en' if en else 'bn'}">{esc(title)}</h1>
<div class="text">{reader_body(lang)}</div>
<section class="gate" aria-labelledby="gate-h"><h2 id="gate-h" lang="en">You have reached the end of the free preview.</h2>
<p lang="en">Sign in free to finish <i lang="{'en' if en else 'bn'}">{esc(title)}</i> — your place is kept.</p><p class="left" lang="en">{left}</p>
<a class="btn btn-primary" href="#" data-proto lang="en">Sign in free</a></section>
</article></main>
''' + footer().replace('<footer class="foot dark">', '<footer class="foot dark rfoot">') + '<script src="reader.js"></script></body></html>'

# ---------------------------------------------------------------- pass
def page_pass():
    return head('Earnalism Pass (Concept A)') + header('pass.html') + '''<main id="main">
<section class="pass-hero dark"><div class="wrap"><p class="eyebrow">Reading pass</p><h1>Make room for possibility.</h1>
<p class="lead">Choose from the available ways to read, listen and learn. Every offer shows its own terms.</p></div></section>
<section class="pass-body"><div class="wrap pgrid">
<div class="col-free"><h2>Reading stays free.</h2><p>Create a free account to keep your place, save highlights and pick up any story on any device. No payment card, no subscription.</p><a class="btn btn-primary" href="library.html">Browse the library</a></div>
<div class="col-pass"><h2>The Pass adds Play story (audio).</h2><p class="ptag">Part of the Pass</p><p class="fine">Every offer shows its own terms. These are the terms the site shows.</p>
<ul class="terms">
<li>Paid once; it does not renew.</li>
<li>Renews automatically until you cancel; cancel any time in Settings, and access lasts to the end of the paid period.</li>
<li>Existing prepaid reading time is not converted into a subscription.</li>
<li>Your price stays the same for as long as you stay a member.</li>
<li>Sold by Paddle.com, our reseller and merchant of record.</li></ul>
<div class="state" role="status"><p class="state-k">Prototype state shown</p><p>The Pass is not on sale in your country right now.</p></div></div>
</div></section></main>
''' + footer() + '</body></html>'

pages = {'index.html': page_index(), 'library.html': page_library(), 'book.html': page_book(),
         'reader.html': page_reader('en'), 'reader-bn.html': page_reader('bn'), 'pass.html': page_pass()}
import re
for name, src in pages.items():
    src = src.replace('@@SHELVES@@', shelves_html())
    src = re.sub(r'(<input type="radio"[^>]*>)(<label[^>]*>.*?</label>)', r'<span class="opt">\1\2</span>', src)
    open(os.path.join(HERE, name), 'w').write(src)
print('built', ', '.join(pages))
