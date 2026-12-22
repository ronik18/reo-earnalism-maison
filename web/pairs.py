"""The two-language pair the Thread and Tongues home page opens with."""


def translation_pair(cards: list[dict], territory: str) -> tuple[dict, dict] | None:
    """The first card that is an original whose live translation is available in `territory`, with that translation as a
    catalogue card. The translation carries its `translation_mark`, so the page can label it. None when there is none."""
    from library.models import Edition
    from library.services import catalog_cards_for
    originals = [card for card in cards if (card.get("translation_mark") or {}).get("kind") != "translation"]
    if not originals:
        return None
    companions = list(Edition.objects.filter(translated_from_id__in=[card["edition_id"] for card in originals], live_revision__isnull=False)
                      .select_related("live_revision", "work").order_by("created_at", "id"))
    available = catalog_cards_for(companions, territory=territory) if companions else {}
    translations = {}
    for edition in companions:
        if available.get(edition.pk):
            translations.setdefault(str(edition.translated_from_id), edition)
    for card in originals:
        edition = translations.get(str(card["edition_id"]))
        if edition:
            mark = {"kind": "translation", "method": edition.translation_method, "credit": edition.translation_credit}
            return card, {**available[edition.pk], "translation_mark": mark}
    return None
