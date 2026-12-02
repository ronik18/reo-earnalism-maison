// Generates the static HTML pages. Run: node build.mjs (from this folder). Output is committed; this script is the source.
import fs from 'node:fs';
const books = JSON.parse(fs.readFileSync('../shared/books.json', 'utf8'));
const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

const giant = [
  '<span class="lead">Every</span> afternoon, as they were coming from school, the children used to go and play in the Giant’s garden.',
  'It was a large lovely garden, with soft green grass. Here and there over the grass stood beautiful flowers like stars, and there were twelve peach-trees that in the spring-time broke out into delicate blossoms of pink and pearl, and in the autumn bore rich fruit. The birds sat on the trees and sang so sweetly that the children used to stop their games in order to listen to them. “How happy we are here!” they cried to each other.',
  'One day the Giant came back. He had been to visit his friend the Cornish ogre, and had stayed with him for seven years. After the seven years were over he had said all that he had to say, for his conversation was limited, and he determined to return to his own castle. When he arrived he saw the children playing in the garden.',
  '“What are you doing here?” he cried in a very gruff voice, and the children ran away.',
  '“My own garden is my own garden,” said the Giant; “any one can understand that, and I will allow nobody to play in it but myself.” So he built a high wall all round it, and put up a notice-board.',
  '@NOTICE',
  'He was a very selfish Giant.',
  'The poor children had now nowhere to play. They tried to play on the road, but the road was very dusty and full of hard stones, and they did not like it. They used to wander round the high wall when their lessons were over, and talk about the beautiful garden inside. “How happy we were there,” they said to each other.',
  'Then the Spring came, and all over the country there were little blossoms and little birds. Only in the garden of the Selfish Giant it was still winter. The birds did not care to sing in it as there were no children, and the trees forgot to blossom. Once a beautiful flower put its head out from the grass, but when it saw the notice-board it was so sorry for the children that it slipped back into the ground again, and went off to sleep. The only people who were pleased were the Snow and the Frost. “Spring has forgotten this garden,” they cried, “so we will live here all the year round.” The Snow covered up the grass with her great white cloak, and the Frost painted all the trees silver. Then they invited the North Wind to stay with them, and he came. He was wrapped in furs, and he roared all day about the garden, and blew the chimney-pots down. “This is a delightful spot,” he said, “we must ask the Hail on a visit.” So the Hail came. Every day for three hours he rattled on the roof of the castle till he broke most of the slates, and then he ran round and round the garden as fast as he could go. He was dressed in grey, and his breath was like ice.',
];

const icons = {
  today: '<path d="M4 5.5c3-1 5.5-.6 8 1 2.5-1.6 5-2 8-1V18c-3-.9-5.5-.5-8 1-2.5-1.5-5-1.9-8-1z"/><path d="M12 6.5V19"/>',
  library: '<path d="M5 4v16M10 6v14M15 4v16M20 8l-2 12"/>',
  pass: '<rect x="3.5" y="7" width="17" height="10" rx="1.5"/><path d="M9 7v10" stroke-dasharray="2 2"/>',
  signin: '<circle cx="12" cy="8.5" r="3.5"/><path d="M5 20c.8-3.8 3.5-5.5 7-5.5s6.2 1.7 7 5.5"/>',
};
const ico = k => `<svg viewBox="0 0 24 24" aria-hidden="true">${icons[k]}</svg>`;
const items = [['index.html', 'today', 'Today'], ['library.html', 'library', 'Library'], ['pass.html', 'pass', 'Pass'], ['#signin', 'signin', 'Sign in']];

const head = (title, extra = '') => `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${title} · Earnalism · Concept D</title>
<link rel="stylesheet" href="../shared/fonts/typography.css">
<link rel="stylesheet" href="style.css">
${extra}</head>`;

const nav = active => items.map(([h, k, t]) => {
  const cur = h === active ? ' aria-current="page"' : '';
  const proto = h === '#signin' ? ' title="Prototype: sign-in is not connected"' : '';
  return `<li><a href="${h}"${cur}${proto}>${ico(k)}<span>${t}</span></a></li>`;
}).join('\n      ');
const tabs = active => items.map(([h, k, t]) => {
  const cur = h === active ? ' aria-current="page"' : '';
  return `<a href="${h}"${cur}>${ico(k)}<span>${t}</span></a>`;
}).join('\n    ');

const footer = `<footer class="foot">
  <a href="#contact">Contact</a><a href="#privacy">Privacy</a><a href="#terms">Terms</a>
  <span style="margin-left:auto">Earnalism · Free access in India · A Reo Enterprise Venture</span>
  <span class="proto" style="flex-basis:100%">Concept D is a design prototype. Buttons that would sign in or buy are not connected to any Earnalism service.</span>
</footer>`;

const shell = (active, body, title, extra = '', scripts = '') => `${head(title, extra)}
<body>
<a class="skip" href="#main">Skip to content</a>
<div class="shell">
  <aside class="rail"><div class="rail-in">
    <a class="plate" href="index.html" aria-label="Earnalism home"><img src="../shared/logo.png" alt="Earnalism — Where Learning Becomes Earning" width="1400" height="500"></a>
    <nav aria-label="Primary"><ul class="nav">
      ${nav(active)}
    </ul></nav>
    <div class="rail-foot"><p>Reading stays free.</p><a class="link" href="library.html#q">Search the library</a></div>
  </div></aside>
  <div class="topbar"><a class="plate" href="index.html" aria-label="Earnalism home"><img src="../shared/logo.png" alt="Earnalism — Where Learning Becomes Earning" width="1400" height="500"></a></div>
  <main id="main"><div class="wrap">
${body}
${footer}
  </div></main>
</div>
<nav class="tabs" aria-label="Primary">
    ${tabs(active)}
</nav>
${scripts}<script src="app.js"></script>
</body>
</html>
`;

/* ───────── home ───────── */
const shelfItems = books.map(b => `<li><a href="book.html?id=${b.id}"><img class="cover" src="../shared/${b.cover}" alt="Cover of ${esc(b.title)}" width="184" height="276" loading="lazy"><h3 lang="${b.lang}">${esc(b.title)}</h3></a></li>`).join('\n      ');
const home = `    <section class="lede" aria-labelledby="h1">
      <p class="eyebrow">The Earnalism reading room</p>
      <h1 id="h1" style="margin-top:12px">Carry a world of stories into your day.</h1>
      <p>Read Bengali and English classics, listen as they are told aloud, and learn through short video series — on the page, in your ears, or on screen.</p>
    </section>

    <section class="quiet" aria-labelledby="quiet-h">
      <a href="book.html" tabindex="-1" aria-hidden="true"><img class="cover" src="../shared/covers/c00.jpg" alt="" width="300" height="450"></a>
      <div>
        <p class="eyebrow" id="quiet-h">Today’s quiet page</p>
        <h2>The Selfish Giant</h2>
        <p class="by">Oscar Wilde</p>
        <p class="excerpt">${giant[0]} ${giant[1].split('. ').slice(0, 1)[0]}.</p>
        <div class="row-actions">
          <a class="btn" href="reader.html">Read the free preview</a>
          <a class="link" href="book.html">About this edition</a>
        </div>
        <p class="meta-line" style="margin-top:16px">10 min · 1 part · English</p>
      </div>
    </section>

    <div class="sec-head">
      <div><h2>On the shelf</h2><p>Every edition is prepared and checked before it goes on the shelf.</p></div>
      <div class="scrollers"><button type="button" data-scroll="-1" data-target="shelf" aria-label="Scroll shelf left">←</button><button type="button" data-scroll="1" data-target="shelf" aria-label="Scroll shelf right">→</button></div>
    </div>
    <ul class="shelf" id="shelf" role="region" aria-label="Editions on the shelf, scrolls sideways" tabindex="0">
      ${shelfItems}
    </ul>

    <div class="sec-head"><div><h2>Three ways in</h2></div></div>
    <div class="ways">
      <div class="way"><h3>Read</h3><p>Pages that turn like paper, with highlights, notes and bookmarks that follow you.</p><a class="link" href="library.html">Open a classic →</a></div>
      <div class="way"><h3>Listen</h3><p>Stories told aloud, chapter by chapter, with speed control and a sleep timer.</p><a class="link" href="library.html?format=listen">Enter the listening room →</a></div>
      <div class="way"><h3>Learn</h3><p>Knowledge series of short video lessons with notes, subtitles and a quick check.</p><span class="proto">Series are not part of this prototype.</span></div>
    </div>

    <section class="invite" aria-labelledby="inv-h">
      <div><p class="eyebrow">Your reading room</p><h2 id="inv-h" style="margin-top:8px">Make room for another chapter.</h2><p>Create a free account to keep your place, save highlights and pick up any story on any device.</p></div>
      <div>
        <ul class="ticks"><li>No payment card, no subscription</li><li>Your place saved across page and voice</li><li>Highlights, notes and lists in your Vault</li></ul>
        <div class="row-actions"><a class="btn" href="#signin" title="Prototype: sign-up is not connected">Start reading free</a><a class="link" href="library.html">Explore the library first</a></div>
      </div>
    </section>`;

/* ───────── library ───────── */
const library = `    <section class="page-head">
      <p class="eyebrow">Library</p>
      <h1 style="margin-top:12px">Find a familiar voice.</h1>
    </section>
    <form class="finder" id="library" role="search" aria-label="Search the library" novalidate>
      <div class="field"><label for="q">Title, creator or topic</label><input id="q" type="search" autocomplete="off"></div>
      <div class="field"><label for="lang">Language</label><select id="lang"><option value="">All languages</option><option value="en">English</option><option value="bn">Bengali</option></select></div>
      <div class="field"><label for="fmt">Format</label><select id="fmt"><option value="">All</option><option value="listen">Read and listen</option></select></div>
      <div class="field"><label for="acc">Access</label><select id="acc"><option>All</option><option>Free preview</option></select></div>
      <details class="more" style="grid-column:1/-1">
        <summary>More filters</summary>
        <div class="grid">
          <div class="field"><label for="house">House</label><select id="house"><option>All</option><option>Classics</option><option>Golpo Stories</option><option>Learn</option><option>Interview preparation</option><option>Series</option><option>Collections</option></select></div>
          <div class="field"><label for="author">Author</label><input id="author" type="text" autocomplete="off"></div>
          <div class="field"><label for="topic">Topic</label><input id="topic" type="text" autocomplete="off"></div>
          <div class="field"><label for="level">Level</label><select id="level"><option>All</option></select></div>
          <div class="field"><label for="dmin">Minimum duration (minutes)</label><input id="dmin" type="number" min="0" inputmode="numeric"></div>
          <div class="field"><label for="dmax">Maximum duration (minutes)</label><input id="dmax" type="number" min="0" inputmode="numeric"></div>
          <div class="field"><label for="pub">Published within (days)</label><input id="pub" type="number" min="0" inputmode="numeric"></div>
          <p class="proto note">Prototype: only Author, Language, Format and the search box change the results here.</p>
        </div>
      </details>
    </form>
    <div class="toolbar"><p class="count" id="count" role="status" aria-live="polite"></p>
    <button class="link" type="button" id="clear" style="background:none;border:0;cursor:pointer;font:inherit;font-weight:600;padding:0">Clear filters</button></div>

    <section class="group" id="en-group" aria-labelledby="en-h">
      <h2 id="en-h">English <small><span id="en-n">2</span> editions</small></h2>
      <ul class="shelf big" id="en-shelf" role="region" aria-label="English editions, scrolls sideways" tabindex="0"></ul>
    </section>
    <section class="group" id="bn-group" aria-labelledby="bn-h">
      <h2 id="bn-h">Bengali <small><span id="bn-n">14</span> editions</small></h2>
      <ul class="index" id="bn-index"></ul>
    </section>
    <div class="empty" id="empty" hidden><h2 style="font-size:1.75rem">Nothing on the shelf matches.</h2><p style="margin-top:8px">Try a shorter search or clear the filters.</p></div>`;

/* ───────── book ───────── */
const book = `    <div class="book" id="book-page">
      <img class="cover" id="book-cover" src="../shared/covers/c00.jpg" alt="Cover of The Selfish Giant" width="360" height="540">
      <div>
        <p class="eyebrow">Earnalism edition</p>
        <h1 id="book-title">The Selfish Giant</h1>
        <p class="by" id="book-by">Oscar Wilde</p>
        <p class="summary" id="book-summary">A giant discovers how kindness brings spring back to his garden.</p>
        <dl class="facts" id="book-facts"><div><dt>Length</dt><dd>10 min · 1 part</dd></div><div><dt>Edition language</dt><dd>English</dd></div><div><dt>Access</dt><dd>Free preview</dd></div></dl>
        <div class="row-actions" id="book-actions"><a class="btn" href="reader.html">Read the free preview</a><button class="link" type="button" style="background:none;border:0;cursor:pointer;font:inherit;font-weight:600;padding:0" title="Prototype: sharing is not connected">Share this title</button></div>
        <p class="aside-note">Sign in to sync your place and notes. Changing the interface language keeps this edition and your reading place.</p>
        <section class="sample" id="book-sample" aria-labelledby="sample-h">
          <h2 id="sample-h">From the first page</h2>
          <div class="reading">
            <p>${giant[0]}</p><p>${giant[1]}</p><p>${giant[2]}</p>
          </div>
          <a class="link" href="reader.html">Continue in the reader →</a>
        </section>
      </div>
    </div>`;

/* ───────── pass ───────── */
const pass = `    <section class="page-head">
      <p class="eyebrow">Earnalism Pass</p>
      <h1 style="margin-top:12px;max-width:12ch">Make room for possibility.</h1>
      <p>Choose from the available ways to read, listen and learn. Every offer shows its own terms.</p>
    </section>
    <dl class="ledger">
      <div><dt>Reading</dt><dd>Reading stays free.</dd></div>
      <div><dt>Play story</dt><dd>The Pass adds Play story (audio).</dd></div>
      <div><dt>Terms</dt><dd>Every offer shows its own terms.</dd></div>
      <div><dt>Prepaid time</dt><dd>Existing prepaid reading time is not converted into a subscription.</dd></div>
    </dl>
    <div class="state" role="status"><strong>The Pass is not on sale in your country right now.</strong><p class="proto" style="margin-top:8px">This is the state the live site showed when it was captured on 2 December 2026. A design must handle it as a first-class state, not an error.</p></div>
    <div class="row-actions" style="margin-top:32px"><a class="btn" href="library.html">Browse the library</a></div>`;

/* ───────── reader ───────── */
const text = giant.map(p => p === '@NOTICE' ? '<p class="noticeboard" aria-label="Notice-board">TRESPASSERS<br>WILL BE<br>PROSECUTED</p>' : `<p>${p}</p>`).join('\n        ');
const readerPage = `${head('The Selfish Giant')}
<body class="reader">
<a class="skip" href="#reader">Skip to the text</a>
<header class="chrome r-top" id="r-top">
  <a class="back" href="book.html" aria-label="Back to The Selfish Giant"><span aria-hidden="true">←&nbsp;</span><span>Back</span></a>
  <span class="name">The Selfish Giant</span>
  <button class="aa" id="aa" type="button" aria-expanded="false" aria-controls="panel" aria-label="Reading comfort"><span aria-hidden="true">Aa</span></button>
</header>
<div class="panel" id="panel" role="group" aria-label="Reading comfort" hidden>
  <fieldset><legend>Text size</legend><div class="size"><button type="button" id="smaller" aria-label="Smaller text">A−</button><output id="size-out" aria-live="polite">20 px</output><button type="button" id="larger" aria-label="Larger text">A+</button></div></fieldset>
  <fieldset><legend>Line spacing</legend><div class="seg"><label><input type="radio" name="lh" value="1.5"><span>Snug</span></label><label><input type="radio" name="lh" value="1.7" checked><span>Easy</span></label><label><input type="radio" name="lh" value="1.95"><span>Airy</span></label></div></fieldset>
  <fieldset><legend>Page</legend><div class="seg"><label><input type="radio" name="theme" value="paper" checked><span>Paper</span></label><label><input type="radio" name="theme" value="sage"><span>Sage</span></label><label><input type="radio" name="theme" value="night"><span>Night</span></label></div></fieldset>
</div>
<main class="page" id="reader">
  <article lang="en">
    <h1>The Selfish Giant</h1>
    <p class="byline">Oscar Wilde</p>
    <div class="text">
        ${text}
    </div>
    <section class="gate" id="gate" aria-labelledby="gate-h">
      <h2 id="gate-h">You have reached the end of the free preview.</h2>
      <p class="big">Sign in free to finish The Selfish Giant — your place is kept.</p>
      <p class="proto" style="font-size:.9375rem">7 minutes left to read</p>
      <a class="btn" href="#signin" title="Prototype: sign-in is not connected">Sign in free</a>
      <p class="proto">Prototype: sign-in is not connected.</p>
    </section>
  </article>
</main>
<footer class="chrome r-bottom" id="r-bottom"><span class="bar" id="bar"></span><span id="pct">0% of the free preview</span><span>Tap the page to show or hide controls</span></footer>
<script src="app.js"></script>
</body>
</html>
`;

const data = `<script type="application/json" id="books-data">${JSON.stringify(books)}</script>\n`;
const write = (f, s) => fs.writeFileSync(f, s);
write('index.html', shell('index.html', home, 'Today'));
write('library.html', shell('library.html', library, 'Library', '', data));
write('book.html', shell('library.html', book, 'The Selfish Giant', '', data));
write('pass.html', shell('pass.html', pass, 'Pass'));
write('reader.html', readerPage);
console.log('built');
