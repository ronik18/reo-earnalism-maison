# Social SEO: be found by people already looking

Every platform is a search engine. A searchable post keeps getting found for months, while a feed post dies in about 48 hours. **Keywords are the lever; hashtags are only a category signal.** The brand trio is fixed, plus topic tags per platform: at most 1 on X and Threads, at most 2 on Instagram and Facebook (HASHTAG_STRATEGY.md).

## Honest status of the data

There are no measured volumes yet. The Hyper SEO tools (`hyperseo_*`) failed to connect on 29 Nov 2026, and nothing here may claim a volume, a rank or "trending". `esm` marks every keyword `"verified": false`. Mark a phrase verified only after one of these checks, recorded with its date:
- platform autocomplete (YouTube, Facebook, Instagram search bars);
- YouTube Studio's search terms report, or Search Console once connected;
- `hyperseo_search_volume_get` / `hyperseo_keyword_difficulty_get` when the Hyper MCP connects, with location India (`2356`) and the US (`2840`) for the diaspora.

## The search language (three scripts of the same intent)

| Intent | Bengali script | Romanized | English |
|---|---|---|---|
| Find a story | «বিচারক» রবীন্দ্রনাথ ঠাকুর, বিচারক গল্প | bicharak rabindranath, bicharak golpo | Bicharak Tagore story |
| Author browse | রবীন্দ্রনাথের ছোটগল্প, গল্পগুচ্ছ | rabindranath tagore golpo, golpoguccho | Tagore short stories |
| Listen | বাংলা অডিওবুক, গল্প শুনুন | bangla audio golpo, bengali audiobook | Bengali audiobook (only for titles with audio) |
| Learn | বাংলা শিখুন গল্পে | — | learn Bengali through stories, Bengali English parallel text |
| Study | (class texts) সারাংশ | golpo summary | Tagore story summary in English |

Write the post in **one** language. Put the romanized and English phrases in the YouTube description and the Facebook/Instagram caption's last line, in natural language and never as a list of tags.

## Per platform: what gets indexed

- **YouTube:** the title leads with the searchable phrase, then the hook. Example: `বিচারক — রবীন্দ্রনাথ ঠাকুরের গল্প | Bicharak by Rabindranath Tagore (Bengali audiobook)`. A 200–300 word description (eav social writes the chapters), captions/SRT, and chapters from the book's own unit titles.
- **Facebook:** the post leads with the exact quote, and the title and author, in Bengali, follow on the next line. The Page name stays `theearnalism`, and the Page's About text carries "Bengali & English books" (SOCIAL_BRAND bio).
- **Instagram:** the caption's first 125 characters, alt text on every card (`esm` writes it), and the name field. Captioned Reels later.
- **X and Threads:** the title and author in the post text. Search there is weak, so this is only a minor surface.
- **Cross-cutting:**
  - descriptive card file names (`<slug>-<n>.png`);
  - the same handle everywhere (@theearnalism);
  - the website's own pages carry the same phrases, through the title-page titles and the sitemap.

## Clusters (evergreen authority)

One post rarely owns a query, so build a cluster around each one:
- **Author cluster:** রবীন্দ্রনাথ ঠাকুর ছোটগল্প. All 14 Bengali titles are Tagore's; each title's posts link one another through the author phrase.
- **Collection cluster:** গল্প-দশক (1895). The trust pillar tells the restoration story once, and every title from it points back.
- **Learning cluster:** side-by-side reading, learning tracks and certificates.

## The triple mention (for video)

When films and Shorts exist, say the title and author in the narration's first sentence, show them on screen in the first 3 seconds, and put them in the caption. All three must point at the same single intent.

## GEO (AI search)

For being cited by ChatGPT or Google AI Overviews, hand off to `social-media-skills:ai-search-optimization`. The title pages and the sitemap are the source those systems read, so improving them is website work (Frontend lane), not a social post.
