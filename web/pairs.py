"""An edition and its translation: the pair the Thread and Tongues home page opens with, and the other side of one book."""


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


def other_tongue(edition_id, territory: str) -> dict | None:
    """The edition on the other side of a translation as a catalogue card: the translation of an original, with its
    `translation_mark`, or the original of a translation. None when there is none available in `territory`."""
    from library.models import Edition
    from library.services import catalog_cards_for
    pair = translation_pair([{"edition_id": str(edition_id)}], territory)
    if pair:
        return pair[1]
    original = Edition.objects.filter(translations=edition_id, live_revision__isnull=False).first()
    return catalog_cards_for([original], territory=territory)[original.pk] if original else None
