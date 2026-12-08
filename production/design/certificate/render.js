// Fills the certificate template for EN and BN sample data and renders A4 PNG/PDF and a phone view.
const fs = require('fs');
const path = require('path');
const qrcode = require('qrcode-generator');
const { chromium } = require('playwright');

const HERE = __dirname;
const REPO = '/home/user/reo-earnalism-maison';
const tpl = fs.readFileSync(path.join(HERE, 'certificate.template.html'), 'utf8');

const corner = (pos) => `<svg class="corner ${pos}" viewBox="0 0 40 40" fill="none" stroke="currentColor" aria-hidden="true">
<path d="M.6 39.4V.6h38.8" stroke-width="1.2"/>
<path d="M6.5 30V12a5.5 5.5 0 0 1 5.5-5.5h18" stroke-width=".7"/>
<path d="M12 12l2.6-2.6L17.2 12l-2.6 2.6z" fill="currentColor" stroke="none"/></svg>`;

function seal(label) {
  const pts = [];
  for (let i = 0; i < 72; i++) {
    const a = (i / 72) * Math.PI * 2, r = i % 2 ? 93 : 98;
    pts.push(`${(100 + r * Math.cos(a)).toFixed(2)},${(100 + r * Math.sin(a)).toFixed(2)}`);
  }
  const r = 67;
  return `<svg class="seal" viewBox="0 0 200 200" role="img" aria-label="${label}">
<defs><linearGradient id="foil" x1="0" y1="0" x2="1" y2="1" gradientTransform="rotate(25 .5 .5)">
<stop offset="0" stop-color="#8C6A2A"/><stop offset=".38" stop-color="#E8CF8A"/><stop offset=".62" stop-color="#B58D3F"/>
<stop offset=".8" stop-color="#F3E2B0"/><stop offset="1" stop-color="#9A7631"/></linearGradient>
<path id="top" d="M${100 - r},100 a${r},${r} 0 0,1 ${2 * r},0"/>
<path id="bottom" d="M${100 - r - 8},100 a${r + 8},${r + 8} 0 0,0 ${2 * (r + 8)},0"/></defs>
<polygon points="${pts.join(' ')}" fill="url(#foil)"/>
<circle cx="100" cy="100" r="85" fill="#FBF6EC"/>
<circle cx="100" cy="100" r="81" fill="none" stroke="#B58D3F" stroke-width="1"/>
<circle cx="100" cy="100" r="53" fill="none" stroke="#B58D3F" stroke-width=".8"/>
<g font-family="DM Sans" font-weight="600" font-size="11.5" fill="#7A5A1E" letter-spacing="2.2" text-anchor="middle">
<text><textPath href="#top" startOffset="50%">THEEARNALISM.COM</textPath></text>
<text><textPath href="#bottom" startOffset="50%">VERIFIED COMPLETION</textPath></text></g>
<g fill="#B58D3F"><circle cx="31" cy="100" r="2"/><circle cx="169" cy="100" r="2"/></g>
<g fill="none" stroke="#7A5A1E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
<path d="M100 84c-8-6-19-8-30-6v34c11-2 22 0 30 6"/><path d="M100 84c8-6 19-8 30-6v34c-11-2-22 0-30 6"/>
<path d="M100 84v34"/></g>
<g stroke="#B58D3F" stroke-width="1.1" stroke-linecap="round"><path d="M77 88c6-1 12 0 17 2M77 95c6-1 12 0 17 2M77 102c6-1 12 0 17 2"/>
<path d="M123 88c-6-1-12 0-17 2M123 95c-6-1-12 0-17 2M123 102c-6-1-12 0-17 2"/></g>
<path d="M100 66l2.2 4.6 5 .7-3.6 3.5.9 5-4.5-2.4-4.5 2.4.9-5-3.6-3.5 5-.7z" fill="#7A5A1E"/>
</svg>`;
}

function qrSvg(url) {
  const qr = qrcode(0, 'M');
  qr.addData(url);
  qr.make();
  return qr.createSvgTag({ cellSize: 1, margin: 0, scalable: true });
}

const bnDigits = (s) => String(s).replace(/\d/g, (d) => '০১২৩৪৫৬৭৮৯'[d]);
const ID = '3f6c2a9e-8b41-4d7e-9c1a-5e2b7d0f4a18'; // sample only

const variants = {
  long: null,
  en: {
    lang: 'en', name: 'Ananya Sen', name_lang: 'en', eyebrow: 'Certificate of completion',
    lead: 'This certifies that', did_before: 'has completed every lesson of the learning track',
    track: 'Reading The Selfish Giant', track_lang: 'en', did_after: '',
    l_lessons: 'Lessons completed', lessons: '4', l_issued: 'Issued', issued: '8 December 2026',
    l_code: 'Certificate ID', l_by: 'Issued by', verify: 'Scan the code to check this certificate online at',
    qr_label: 'QR code linking to this certificate’s verification page', seal_label: 'Earnalism seal: verified completion',
  },
  bn: {
    lang: 'bn', name: 'অনন্যা সেন', name_lang: 'bn', eyebrow: 'সমাপ্তির শংসাপত্র',
    lead: 'এই মর্মে প্রত্যয়ন করা হচ্ছে যে', did_before: '',
    track: 'বিচারক পাঠ', track_lang: 'bn', did_after: 'শিক্ষাপথের সব পাঠ সম্পূর্ণ করেছেন',
    l_lessons: 'সম্পন্ন পাঠ', lessons: bnDigits(4), l_issued: 'প্রদানের তারিখ', issued: `${bnDigits(8)} ডিসেম্বর ${bnDigits(2026)}`,
    l_code: 'শংসাপত্র নম্বর', l_by: 'প্রদানকারী', verify: 'কোডটি স্ক্যান করে শংসাপত্রটি অনলাইনে যাচাই করুন',
    qr_label: 'এই শংসাপত্র যাচাইয়ের পাতার QR কোড', seal_label: 'Earnalism সিল: যাচাইযোগ্য সমাপ্তি',
  },
};

function fill(v) {
  const url = `https://theearnalism.com/${v.lang}/certificates/${ID}/`;
  const len = [...v.name].length;
  const data = { ...v, name_size: len > 48 ? 'xlong' : len > 26 ? 'long' : '', iso: '2026-12-08', code: ID, short_url: 'theearnalism.com',
    fonts: `file://${REPO}/static/maison/fonts`, logo: `file://${REPO}/static/maison/logo.png`,
    seal: seal(v.seal_label), qr: qrSvg(url) };
  let html = tpl.replace(/\{\{corner:(\w+)\}\}/g, (_, p) => corner(p));
  html = html.replace(/\{\{(\w+)\}\}/g, (_, k) => (k in data ? data[k] : ''));
  // Drop empty sentence slots so they take no space.
  return html.replace(/<p class="did"><\/p>/g, '');
}

(async () => {
  const out = path.join(HERE, 'out');
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch();
  variants.long = { ...variants.en, name: 'Sreemoyee Bandyopadhyay Chattopadhyay-Rahman of Shantiniketan' };
  for (const [k, v] of Object.entries(variants)) {
    const file = path.join(out, `certificate-${k}.html`);
    fs.writeFileSync(file, fill(v));
    const page = await browser.newPage({ viewport: { width: 1171, height: 842 }, deviceScaleFactor: 2 });
    await page.goto(`file://${file}`);
    await page.evaluate(() => document.fonts.ready);
    await page.locator('.sheet').screenshot({ path: path.join(out, `certificate-a4-${k}.png`) });
    await page.emulateMedia({ media: 'print' });
    await page.pdf({ path: path.join(out, `certificate-a4-${k}.pdf`), format: 'A4', landscape: true, printBackground: true });
    await page.close();
    const phone = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
    await phone.goto(`file://${file}`);
    await phone.evaluate(() => document.fonts.ready);
    await phone.screenshot({ path: path.join(out, `certificate-phone-${k}.png`), fullPage: true });
    await phone.close();
  }
  await browser.close();
})();
