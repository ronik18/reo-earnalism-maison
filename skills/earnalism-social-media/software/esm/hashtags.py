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
    # Platform capabilities (owner request, 8 Dec 2026): the whole platform, not only the stories.
    "cap_reading": ["#ReadOnline", "#FreeReading", "#DigitalLibrary", "#OnlineLibrary", "#ReadMore", "#ReadingIsFun"],
    "cap_listening": ["#Audiobooks", "#ListenToStories", "#BengaliAudiobook", "#AudioStories", "#Podcast"],
    "cap_visual": ["#VisualStorytelling", "#StoryFilm", "#AnimatedStory", "#IllustratedStory", "#ShortFilm"],
    "cap_bilingual": ["#BilingualReading", "#ParallelText", "#BengaliEnglish", "#LearnBengali", "#Translation"],
    "cap_learning": ["#OnlineLearning", "#LifelongLearning", "#Elearning", "#LearnOnline", "#QuizTime",
                     "#Certificate", "#SelfLearning"],
    "cap_knowledge": ["#ScienceFacts", "#DidYouKnow", "#GeneralKnowledge", "#Knowledge", "#CuriousFacts"],
    "cap_classroom": ["#Teachers", "#ClassroomResources", "#TeachingResources", "#EdTech", "#Worksheets"],
}

# Capability groups a whole-platform (brand) post rotates through, so over a week every capability is
# tagged. Content posts add only the capability that is really in that post.
CAPABILITIES = ["cap_reading", "cap_learning", "cap_bilingual", "cap_knowledge", "cap_visual",
                "cap_listening", "cap_classroom"]

# Which clusters a post draws from, in priority order, by what the post is about.
PROFILES = {
    "bn": ["author_tagore", "bengali_lit_bn", "cap_reading", "bengali_lit_en", "world_lit", "campaign", "community",
           "story"],
    "en_translation": ["author_tagore", "cap_bilingual", "bengali_lit_en", "translation", "cap_reading", "world_lit",
                       "campaign"],
    "en": ["author_wilde", "world_lit", "cap_reading", "story", "campaign"],
    "audio": ["cap_listening", "audio", "bengali_lit_bn", "bengali_lit_en", "campaign", "world_lit"],
    "visual": ["cap_visual", "bengali_lit_en", "story", "campaign", "world_lit"],
    "learning": ["cap_learning", "learning", "bengali_lit_en", "campaign"],
    "brand": ["cap_reading", "cap_learning", "cap_bilingual", "cap_listening", "cap_visual", "cap_knowledge",
              "cap_classroom", "campaign", "bengali_lit_en", "world_lit", "bengali_lit_bn"],
    "educators": ["educators", "cap_classroom", "cap_learning", "bengali_lit_en", "campaign"],
    "science": ["cap_knowledge", "science", "cap_learning", "campaign"],
}

# Threads allows a single topic tag: the most searchable one per profile.
THREADS_TOPIC = {"bn": "#বাংলাগল্প", "en_translation": "#BengaliLiterature", "en": "#ClassicLiterature", "audio": "#BengaliAudiobook",
                 "visual": "#VisualStorytelling", "learning": "#OnlineLearning",
                 "brand": "#BengaliLiterature", "educators": "#EdTech", "science": "#ScienceFacts"}


def profile_for(title: dict) -> str:
    if title.get("ai_translation"):
        return "en_translation"
    return "bn" if title.get("language") == "bn" else "en"


def select(profile: str, platform: str, seed: int = 0, author_cluster: str = None) -> list:
    """Brand tags for the platform, then `DISCOVERY[platform]` discovery tags drawn round-robin across the
    profile's clusters, starting at a seed-dependent position inside each cluster, so consecutive posts
    rotate through the bank instead of repeating one block."""
    clusters = list(PROFILES[profile])
    if profile == "brand":
        # Whole-platform posts lead with a different capability each time, so a week of posts
        # covers reading, learning, bilingual, listening, visual stories, facts and classroom.
        caps = [c for c in clusters if c in CAPABILITIES]
        k = seed % len(caps)
        clusters = caps[k:] + caps[:k] + [c for c in clusters if c not in CAPABILITIES]
    elif platform == "threads":
        return [THREADS_TOPIC[profile]]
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
