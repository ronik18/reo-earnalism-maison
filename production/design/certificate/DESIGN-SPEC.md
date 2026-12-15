# Completion certificate: premium design (8 Dec 2026)

**Status:** the design is approved through the `design:design-critique` sign-off below. It has not been implemented, and implementation needs the owner's go-ahead to change the live certificate page. It is a handoff to the **Frontend lane** (`templates/web/certificate.html`, `static/`). Root does not edit those files.

## Files

| File | What it is |
|---|---|
| `certificate.template.html` | Self-contained HTML and CSS on the DESIGN.md tokens, with `{{slots}}`. Handles screen, print (A4 landscape) and phone. |
| `render.js` | Fills the template with sample data and renders the PNG, PDF and phone files. Uses the site's own `qrcode-generator@2.0.4` and the Playwright Chromium preinstalled in this environment. |
| `certificate-a4-en.png/.pdf`, `certificate-a4-bn.png/.pdf` | A4 landscape. Each PDF is one A4 page. |
| `certificate-phone-en.png`, `certificate-phone-bn.png` | 390 px phone layout. |
| `certificate-a4-long.png` | Stress test with a 61-character name. |

The names and the ID are **sample data** ("Ananya Sen", ID `3f6c2a9e-…`). The track titles are real: *Reading The Selfish Giant* and *বিচারক পাঠ*.

## Design

- **The page is a bound book.** It sits on laid ivory paper with a rose wash and a recessed paper-deep corner. A burgundy **spine** runs down the left edge, with `THEEARNALISM.COM` in gold-on-binding and a foil hairline on its edge. On phones the spine becomes a 14 px top band.
- **Gold appears only as fine edges** (DESIGN.md): a double hairline frame, small corner fleurons, and a foil rule under the name. The one sculpted mark is the **seal**: a foil rosette rim around a paper disc. Its ring text is `THEEARNALISM.COM` / `VERIFIED COMPLETION` in gold-text on paper, with the open-book mark in the centre. No text sits on the foil.
- **Logo:** the official `static/maison/logo.png`, unmodified, on paper, 92 px tall.
- **Type and reading order:**
  1. Eyebrow: DM Sans 600, tracked. Bengali is set without tracking or caps.
  2. Lead: Cormorant 500.
  3. **Name**: Cormorant 600 at 76 px, falling to 56 or 42 px for names over 26 or 48 characters. Bengali names use Noto Serif Bengali 600.
  4. Track title: Cormorant 600 in binding burgundy.
  5. A facts row of lessons completed, issued date and certificate ID.
- **Bengali reads naturally:** "এই মর্মে প্রত্যয়ন করা হচ্ছে যে · নাম · *ট্র্যাক* · শিক্ষাপথের সব পাঠ সম্পূর্ণ করেছেন". The title comes before the verb, so there are separate `did_before` and `did_after` slots. Bengali digits are used for the count and the date.
- **Footer:**
  - Issuer: `theearnalism.com` with both taglines.
  - Seal.
  - A verification line and a QR code holding the real verification URL `https://theearnalism.com/<locale>/certificates/<uuid>/`.
  - The QR code is **hidden on phone screens**, where it can't be scanned, and always shown in print.
- **Honest by design:** there is no signature, signatory or accreditation claim. Every value comes from `learning.Certificate`: `display_name`, the track title and locale, `lessons_completed`, `issued_at` and `id`.

## Handoff to the Frontend lane

1. Port the CSS into `static/maison/bf/pages.css`, scoped under `.bfp-certificate`, and load the fonts from the existing `@font-face` set instead of `file://`.
2. Template slot mapping:
   - `name` → `certificate.display_name`
   - `track` → `certificate.track_title` with `lang=certificate.track_locale`
   - `lessons` → `lessons_completed`
   - `issued` → `issued_at|date:'j F Y'`, with Bengali digits in `bn`
   - `code` → `certificate.certificate_id`
   - QR → `share_url`
   - `name_size` → `long` or `xlong` by `display_name|length`
   - UI strings → new `web/i18n.py` keys, so the Bengali `did_after` ordering above is available
3. Render the QR code server-side or with the existing `qrcode-generator` client import, as an inline SVG with `role="img"` and an aria-label.
4. Keep the page actions **outside** the sheet, hidden in print: **Download PDF** (`window.print()` with `@page A4 landscape`), **Share on LinkedIn** (the add-to-profile URL with the share URL), **Copy link**, and the owner's **Withdraw** form.
5. Add an `og:image` share card (1200×630) cropped from the sheet. This is a follow-up; the sheet already composes well at that crop.

## Accessibility

- Measured contrast on paper `#FBF6EC`:
  - ink: 16.4:1
  - ink-soft: 8.2:1
  - gold-text: 6.4:1. Labels are 10.5 px or larger at 600 weight; AA passes for all small text.
  - binding burgundy on paper: 11:1
  - gold-on-binding on the spine: 9.6:1
- The seal's ring text is decorative. The SVG carries `role="img"` and an aria-label.
- The name is the page's `h1`, and the facts row is a `<dl>`.
- `lang` is set on the name and the track title, so screen readers switch voice for Bengali.

## Design critique sign-off (`design:design-critique`, 8 Dec 2026)

**Overall impression.** It reads as a premium, book-bound certificate: the name, then the track, then the proof, in that order. The biggest risks, all now fixed or noted, were edge cases: long names, the phone QR code and the footer's balance.

| Finding | Severity | Resolution |
|---|---|---|
| A long `display_name` (up to 100 characters) would overflow at 76 px | 🔴 Critical | Fixed: `long` and `xlong` size steps, balanced wrapping. Verified with a 61-character name (`certificate-a4-long.png`). |
| A QR code on a phone screen can't be scanned by the same device | 🟡 Moderate | Fixed: hidden at ≤760 px on screen, kept in print. The page offers Copy link and Share instead (handoff item 4). |
| The seal's ring text started mid-phrase and read upside-down | 🟡 Moderate | Fixed: split into a top arc and a bottom arc, both readable. |
| Corner marks read as arrows | 🟢 Minor | Fixed: replaced with fleurons. |
| The verification URL broke mid-word ("certificate / s/") | 🟢 Minor | Fixed: shows the domain only; the QR code and the ID carry the full path. |
| `theearnalism.com` appears both as issuer and in the verification line | 🟢 Minor | Accepted: one names who issued it, the other where to check it. |
| The logo's own lockup includes the flag and "Where Learning Becomes Earning" | 🟢 Note | The logo pixels are protected and left unmodified. Any change is the owner's call. |

- **Visual hierarchy:** the eye goes to the name first (correct). Then it moves down through the foil rule to the track, the facts row and the seal. The seal anchors the bottom centre without competing with the name.
- **Consistency:** DESIGN.md tokens only. The scale and the 2 px square paper corners follow the spec. Foil is never behind text, and display type is never set in all caps.

**Signed off** for implementation, subject to the owner approving the change to the live certificate page.
