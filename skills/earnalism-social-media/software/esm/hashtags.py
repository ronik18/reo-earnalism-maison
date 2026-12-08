"""Hashtag bank and per-platform selection (owner decision, 8 Dec 2026).

Breadth comes from rotation, not from piling tags onto one post: each post draws a different,
relevant slice of a large bank, inside each platform's limit. Hashtags categorise a post and help search;
they are not a reach multiplier. The keyword layer (caption first line, on-screen text, spoken words)
does more for discovery.

Brand tags per platform (owner decision, 8 Dec 2026, amending HASHTAG_STRATEGY.md's trio rule):
  YouTube, Facebook, LinkedIn: the trio; Instagram and X: #theearnalism only;
  Threads: no brand tag (Threads takes one topic tag; the brand is in the text); WhatsApp: none.

Every tag here is a candidate, not a measured one: vet it on the platform's tag page before relying on it
(real posts, on topic, not spam or banned), and retire any that fail. No volumes are claimed.
"""

TRIO = ["#earnalism", "#learnalism", "#theearnalism"]
BRAND = {"youtube": TRIO, "facebook": TRIO, "linkedin": TRIO,
         "instagram": ["#theearnalism"], "x": ["#theearnalism"], "threads": [], "whatsapp": []}
# Discovery (non-brand) tags each platform takes; totals stay inside each platform's limit:
# YouTube 12 of a 15 maximum, Facebook 6, LinkedIn 5, Instagram 5 (hard cap), X 2, Threads 1.
DISCOVERY = {"youtube": 9, "facebook": 3, "linkedin": 2, "instagram": 4, "x": 1, "threads": 1, "whatsapp": 0}

# Clusters (the 8 tag types: topic, niche, community, author, format, language, location, campaign).
BANK = {
    "author_tagore": ["#RabindranathTagore", "#Tagore", "#রবীন্দ্রনাথ", "#রবীন্দ্রনাথঠাকুর"],
    "author_wilde": ["#OscarWilde", "#TheSelfishGiant", "#FairyTales"],
    "bengali_lit_bn": ["#বাংলাগল্প", "#বাংলাসাহিত্য", "#ছোটগল্প", "#গল্পগুচ্ছ", "#বাংলাবই", "#গল্প"],
    "bengali_lit_en": ["#BengaliLiterature", "#BanglaGolpo", "#BengaliStories", "#BengaliBooks",
                       "#BanglaSahitya", "#BengaliShortStories"],
    "world_lit": ["#ClassicLiterature", "#ShortStories", "#ClassicBooks", "#IndianLiterature",
                  "#WorldLiterature", "#Bookstagram", "#BookLovers", "#ReadingCommunity", "#BookRecommendations",
                  "#Literature"],
    "story": ["#Storytelling", "#ShortStory", "#ClassicStories", "#StoryTime", "#MustRead"],
    # Audio tags only for posts about a title that has published audio (profile "audio").
    "audio": ["#Audiobook", "#BengaliAudiobook", "#Audiobooks", "#AudioStory", "#Storytelling", "#StoryTime"],
    "learning": ["#LearnBengali", "#BengaliLanguage", "#BilingualReading", "#LanguageLearning",
                 "#LearningThroughStories", "#ParallelText"],
    "translation": ["#Translation", "#LiteraryTranslation", "#BengaliToEnglish"],
    "community": ["#Bengali", "#Bangla", "#Kolkata", "#BengaliDiaspora", "#বাঙালি"],
    "educators": ["#EdTech", "#Education", "#TeachingResources", "#DigitalLibrary", "#Teachers",
                  "#ClassroomResources", "#CSR"],
    "science": ["#ScienceFacts", "#DidYouKnow", "#Science", "#LearnSomethingNew", "#CuriousFacts"],
    "campaign": ["#গল্পেশেখা", "#StoriesThatTeach"],
}

# Which clusters a post draws from, in priority order, by what the post is about.
PROFILES = {
    "bn": ["author_tagore", "bengali_lit_bn", "bengali_lit_en", "world_lit", "campaign", "community", "story"],
    "en_translation": ["author_tagore", "bengali_lit_en", "translation", "learning", "world_lit", "campaign"],
    "en": ["author_wilde", "world_lit", "story", "campaign", "learning"],
    "audio": ["audio", "bengali_lit_bn", "bengali_lit_en", "campaign", "world_lit"],
    "brand": ["campaign", "bengali_lit_en", "world_lit", "learning", "story", "bengali_lit_bn", "community"],
    "educators": ["educators", "learning", "bengali_lit_en", "campaign"],
    "science": ["science", "campaign", "learning"],
}

# Threads allows a single topic tag: the most searchable one per profile.
THREADS_TOPIC = {"bn": "#বাংলাগল্প", "en_translation": "#BengaliLiterature", "en": "#ClassicLiterature", "audio": "#BengaliAudiobook",
                 "brand": "#BengaliLiterature", "educators": "#EdTech", "science": "#ScienceFacts"}


def profile_for(title: dict) -> str:
    if title.get("ai_translation"):
        return "en_translation"
    return "bn" if title.get("language") == "bn" else "en"


def select(profile: str, platform: str, seed: int = 0, author_cluster: str = None) -> list:
    """Brand tags for the platform, then `DISCOVERY[platform]` discovery tags drawn round-robin across the
    profile's clusters, starting at a seed-dependent position inside each cluster, so consecutive posts
    rotate through the bank instead of repeating one block."""
    if platform == "threads":
        return [THREADS_TOPIC[profile]]
    clusters = list(PROFILES[profile])
    if author_cluster and author_cluster in BANK:
        clusters = [author_cluster] + [c for c in clusters if not c.startswith("author_")]
    want, picked, round_ = DISCOVERY[platform], [], 0
    while len(picked) < want and round_ < 12:
        for c in clusters:
            tags = BANK[c]
            tag = tags[(seed + round_) % len(tags)]
            if tag not in picked:
                picked.append(tag)
            if len(picked) == want:
                break
        round_ += 1
    return BRAND[platform] + picked
