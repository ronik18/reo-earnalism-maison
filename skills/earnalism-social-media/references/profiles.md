# Profile kit: every field on every platform

Owner request, 4 Dec 2026: present theearnalism as a premium, professional digital storytelling and learning platform, with every profile field rewritten for search and growth. This kit replaces the 12 Nov shared bio in [SOCIAL_BRAND.md](../../earnalism-video/references/SOCIAL_BRAND.md) and keeps its icon, handle and links.

## Rules

- **Truth:** every claim below is live on theearnalism.com today:
  - free reading;
  - narrated editions of selected titles;
  - side-by-side reading on paired titles;
  - learning tracks with quizzes and certificates;
  - classroom mode and worksheets.

  Don't add counts, prices, awards or "No. 1". Don't promise dates.
- **Keep:** the handle `@theearnalism` and the brand hashtag trio.
- **Profile picture (owner choice, 8 Dec 2026):** `production/social/profile/square-icon.png`, the Earnalism emblem from the official logo, pixels unchanged (`square-icon-transparent.png` where a transparent background is wanted). Use it on every platform so all profiles match the YouTube banner and the website icon. It replaces the black diamond icon.
- **Name limits:**
  - Instagram allows 2 name changes in 14 days.
  - Facebook's Page name is locked until 11 Jan 2027, so don't try it before then.
  - If an editor refuses a change, record the message and leave the old value.
- **Links:** every profile link carries tags so signups count by platform: `utm_source=<platform>&utm_campaign=profile&utm_content=<field>`. Any tagged page keeps the tags through signup (`web/views.py`).
- **Images:**
  - Banners are in `production/social/profile/`. They are drawn by `esm/banners.py` from the brand palette and fonts, with the icon pasted unchanged.
  - Upload them as they are. Don't let a platform's "enhance" or crop tool redraw the logo.
- **Hashtags in profiles:**
  - Bios on Instagram, X, Threads and Facebook carry the campaign tag `#গল্পেশেখা`; X and Threads also carry `#theearnalism`. The YouTube channel description ends with its 10-tag line.
  - LinkedIn's tagline and overview carry none, because LinkedIn company pages don't link hashtags.
  - Posts carry the full per-platform sets from `esm/hashtags.py`.
- **Taglines (owner request, 8 Dec 2026), one Bengali and one English, always together on one line:**
  - Bengali: *গল্পে শেখা, শেখায় গল্প*
  - English: *Stories that teach. Learning that stays.*
- **Platform line, under the taglines** (the whole platform, not only the classics): *Books · Audiobooks · Visual stories · Science & facts · Learning tracks · Classroom*. Every item is live today; remove one if it ever stops being true.

## YouTube: @theearnalism (YouTube Studio → Customization, then Settings)

| Field | Value |
|---|---|
| Name | `theearnalism` (unchanged) |
| Handle | `@theearnalism` (unchanged) |
| Banner | `production/social/profile/youtube-banner-collage.png` (owner choice, 8 Dec 2026): a wall of the live covers under a burgundy veil, with the official Earnalism logo on an ivory card inside the 1546×423 safe area. The plainer `youtube-banner.png` is the fallback. |
| Picture | `production/social/profile/square-icon.png` (1080×1080, the Earnalism emblem cropped from `static/maison/logo.png`, same mark as the site's app icon; it survives the circular crop) |
| Watermark | the icon, "entire video" |
| Description (channel About box) | the block below (943 of 1000, counted the way YouTube counts: emoji 2, line breaks 2). This is not the brand-intro video description, which goes in the video's own 5,000-character box |
| Links (in this order; the first shows on the banner) | 1. `Read free stories` → `https://theearnalism.com/en/?utm_source=youtube&utm_campaign=profile&utm_content=links` · 2. `Instagram` → https://www.instagram.com/theearnalism/ · 3. `Facebook` → https://www.facebook.com/theearnalism/ · 4. `X` → https://x.com/theearnalism · 5. `LinkedIn` → https://www.linkedin.com/company/theearnalism/ · 6. `Threads` → https://www.threads.com/@theearnalism |
| Links on banner | first 1 link |
| Contact info | the business email the owner already uses (not changed here) |
| Settings → Channel → Basic info → Keywords | below (278/500 characters) |
| Settings → Channel → Country | India |
| Settings → Upload defaults | Category **Education**; title and video language **Bengali** (English for English titles); caption certification: none; description template = the last paragraph of the channel description + `#earnalism #learnalism #theearnalism` |
| Audience (Made for kids) | the owner decides per video. Teen/adult-rated stories (most titles) are **No**. Don't set "Yes" channel-wide. |
| Home tab layout | Trailer for non-subscribers: the first finished audiobook film when one exists, otherwise the best-performing Short. Featured video for returning subscribers: latest upload. Sections: "Story Shorts", "Audiobook films", "Curious facts" (create these playlists, empty ones hidden until filled) |

Channel description:

```
Stories that teach. Learning that stays. গল্পে শেখা, শেখায় গল্প।

theearnalism is a digital library where stories and learning meet: classic Bengali and English stories by Rabindranath Tagore, Oscar Wilde and more, restored from their original editions and free to read.

On this channel:
• Short videos on science and curious facts
• Story Shorts and audiobook films of classic stories, added as each one is finished

On theearnalism.com:
• Read every released story free, in Bengali or English
• Listen to narrated editions of selected titles
• Read Bengali and English side by side (AI translations are labelled)
• Learning tracks with quizzes and a completion certificate
• Classroom mode for teachers

New videos every week. Subscribe, and start reading free at theearnalism.com

#earnalism #learnalism #theearnalism #BengaliLiterature #বাংলাগল্প #RabindranathTagore #Audiobooks #ReadOnline #OnlineLearning #ScienceFacts
```

Channel keywords (paste exactly, quotes included):

```
"bengali audiobook" "bangla golpo" "rabindranath tagore stories" "tagore short stories" "bengali short stories" "bangla audio golpo" "classic stories" "bengali literature" "learn bengali" "bengali english parallel text" "story audiobook" "golpoguccho" "theearnalism" "earnalism"
```

## Instagram: @theearnalism (phone app → Edit profile; links can only be edited in the app)

| Field | Value |
|---|---|
| Name (search-weighted) | `theearnalism | Bengali stories & audiobooks` (43/64). The handle stays `theearnalism`. |
| Username | `theearnalism` (unchanged) |
| Pronouns | empty |
| Bio | the block below (143/150) |
| Links | 1. `Read free: <this week's title>` → that week's first featured title page, `https://theearnalism.com/en/titles/<edition_id>/?utm_source=instagram&utm_campaign=<slug>&utm_content=bio` (`edition_id` from `production/social/catalogue.json`) · 2. `theearnalism.com` → `https://theearnalism.com/en/?utm_source=instagram&utm_campaign=profile&utm_content=website` |
| Category (Professional dashboard → Edit profile → Category) | **Education website** (if not offered: **Education**). Display category: on |
| Contact options | email button on; no phone |
| Threads badge | on |
| Story highlights | four covers from quote-card style: **Read free** (each week's story card), **Listen** (narration clips), **Learn** (track and certificate posts), **About** (what theearnalism is) |
| Pinned posts | up to 3: the best-performing quote card, a "How to read free" carousel, and The Hungry Stone side-by-side post |
| Alt text | write it on every post; `esm` provides it in `posts.json` |

Bio:

```
Bengali & English classics, free to read
Listen · read side by side · learn with quizzes
গল্পে শেখা, শেখায় গল্প #গল্পেশেখা
↓ This week's story
```

## Facebook Page: theearnalism (Meta Business Suite → Settings → Page info, or the Page → Edit details)

| Field | Value |
|---|---|
| Page name | **do not change before 11 Jan 2027** (locked). Then: `theearnalism` |
| Username | `theearnalism` (unchanged) |
| Categories (up to 3) | **Education website**, **Publisher**, **Book** |
| Intro / Bio | `Classic Bengali & English stories, free to read. Listen, read side by side and learn. #গল্পেশেখা` (96/101) |
| Description / About | the block below (197/255) |
| Website | `https://theearnalism.com/en/?utm_source=facebook&utm_campaign=profile&utm_content=website` |
| Action button | **Learn more** → `https://theearnalism.com/en/?utm_source=facebook&utm_campaign=profile&utm_content=button` |
| Cover photo | `production/social/profile/facebook-cover-collage.png` (1640×856; the card sits where both the desktop and mobile crops show it). Plain fallback: `facebook-cover.png` |
| Featured | pin this week's quote card post |
| Contact | business email (unchanged); no phone |

Description:

```
A storytelling library for learning: read classic Bengali & English stories free at theearnalism.com, listen to narrated editions, read side by side and learn with quizzes. গল্পে শেখা, শেখায় গল্প।
```

## X: @theearnalism (Profile → Edit profile)

| Field | Value |
|---|---|
| Name | `theearnalism · Bengali & English stories` (40/50) |
| Bio | the block below (159/160) |
| Location | `India` |
| Website | `https://theearnalism.com/en/?utm_source=x&utm_campaign=profile&utm_content=website` |
| Header | `production/social/profile/x-header-collage.png` (1500×500; the card sits right of the avatar). Plain fallback: `x-header.png` |
| Pinned post | the best-performing quote post of the week, with its link in the first reply |
| Professional category (if a professional account) | **Education** |

Bio:

```
A storytelling library: classic Bengali & English stories, free to read, with narration, side-by-side translation and learning tracks. #গল্পেশেখা #theearnalism
```

## Threads: @theearnalism (Profile → Edit profile)

| Field | Value |
|---|---|
| Bio | the block below (131/150) |
| Link | `https://theearnalism.com/en/?utm_source=instagram&utm_campaign=profile&utm_content=threads-link` (Threads signups count under `instagram`; `utm_content` tells them apart) |

Bio:

```
Classic Bengali & English stories, free to read. Listen, read side by side, learn.
গল্পে শেখা, শেখায় গল্প #গল্পেশেখা #theearnalism
```

## LinkedIn company page: theearnalism (Admin view → Edit page)

| Field | Value |
|---|---|
| Name | `theearnalism` (unchanged) |
| Tagline | `A storytelling library for learning: classic Bengali & English stories, free to read, hear and study.` (101/120) |
| Overview | the block below (992/2000) |
| Website | `https://theearnalism.com/en/?utm_source=linkedin&utm_campaign=profile&utm_content=website` |
| Industry | **E-Learning Providers** |
| Organization type | Privately held (unchanged unless different in fact) |
| Company size | unchanged (do not inflate) |
| Specialties | Bengali literature · Classic stories · Audiobooks · Digital library · Bilingual reading · Learning tracks · Classroom resources · Storytelling · Educational content · Bengali language learning |
| Custom button | **Visit website** → the website link above |
| Cover image | `production/social/profile/linkedin-cover-collage.png` (1128×191; the logo on the left, the taglines and platform line on the right). Plain fallback: `linkedin-cover.png` |
| Logo | `production/social/profile/square-icon.png` |

Overview:

```
theearnalism is a digital storytelling library built for learning. We publish classic Bengali and English stories in carefully restored editions that anyone can read free at theearnalism.com, and we turn them into narrated audio, illustrated films and short story clips.

What readers get:
• Free reading of every released story, in Bengali or English
• Narrated editions of selected titles
• Bengali and English side by side on paired titles, with AI translations clearly labelled
• Learning tracks with quizzes and a completion certificate

For schools, tuition centres and CSR programmes:
• Classroom mode: project any released story full screen, with large type and step-by-step reading
• Printable worksheets and answer keys from each learning track
• No student accounts needed

Every story we publish is checked for its exact edition and its rights before release, and every quote we share is the book's own words.

Teachers, schools and partners: write to us through theearnalism.com.
```

## WhatsApp Channel: theearnalism

| Field | Value |
|---|---|
| Name | `theearnalism` |
| Description | `Bengali & English classic stories from theearnalism: one exact line from the book, and a link to read the whole story free. গল্পে শেখা, শেখায় গল্প।` |
| Icon | `production/social/profile/square-icon.png` |

## After every change

1. Reload the public profile while logged out, or in a private window.
2. Confirm the saved text matches this kit character for character, including the Bengali text and the tagged links.
3. Record the date, field and result, or the platform's exact refusal message, in `.local/profile-update-report.md`.
