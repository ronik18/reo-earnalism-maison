"""Social post queue: a post that passes every automatic check is approved as soon as it is queued.

There is no review page and nobody approves a post (owner instruction of 23 December 2026). `post` items have ref
`social/<edition_slug>/<post_id>`; their `sha256` is the bound content hash
`prepare(manifest, asset_root)['candidate_sha256']` (operations/social_delivery/bridge.py) of the production bundle the
summary names. `queue` validates the post summary schema (POST_SUMMARY) and requires that hash; post_approved prepares
the bundle again before any provider call and refuses REVIEW_ITEM_CHANGED if it moved on.

The checks (auto_checks): the edition is live, the owner's cover is named, the words are exact, AI is labelled, no
claims and not sponsored; a missing flag counts as not passing. A post that passes is `approved` with `standing=True`
(approved by the checks, not by a person). A post that fails one stays `pending` and is never uploaded; queue it again
once it passes.

ReviewItem rows of the other kinds (clearance, cover, edition), and `post` rows with `decided_by`, are history from the
removed review page. Nothing writes them now.
"""
import json
import re
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from core.api import DomainError
from core.services import audit
from .models import ReviewItem
from .social_delivery import prepare

# One post-summary schema, validated in queue(): field -> required type.
POST_SUMMARY = {'edition_slug': str, 'bundle_manifest': str, 'asset_root': str, 'destination_key': str,
                'account_id': str, 'post_id': str, 'cover_sha256': str, 'exact_words': bool, 'ai': bool,
                'ai_labelled': bool, 'claims': list, 'sponsored': bool}
POST_REFS = ('bundle_manifest', 'asset_root')
POST_TEXT = ('edition_slug', 'bundle_manifest', 'asset_root', 'destination_key', 'account_id', 'post_id')


def auto_checks(item):
    """Failure codes for a post item; an empty list means every check passes and it needs no approval."""
    summary = item.summary or {}
    failures = []
    slug = summary.get('edition_slug')
    from library.models import Edition
    if not slug or not Edition.objects.filter(slug=slug, live_revision__state='live').exists():
        failures.append('EDITION_NOT_LIVE')
    if not summary.get('cover_sha256'):
        failures.append('NO_OWNER_COVER')
    if summary.get('exact_words') is not True:
        failures.append('NOT_EXACT_WORDS')
    # Fail closed: a missing flag never passes. `ai` must be explicitly False, or AI must be labelled.
    if summary.get('ai') is not False and summary.get('ai_labelled') is not True:
        failures.append('AI_NOT_LABELLED')
    if 'claims' not in summary or summary['claims']:
        failures.append('HAS_CLAIMS')
    if summary.get('sponsored') is not False:  # sponsored posts are held
        failures.append('SPONSORED')
    return failures


def _resolve(ref):
    root = Path(settings.BASE_DIR).resolve()
    path = (root / ref).resolve()
    if Path(ref).is_absolute() or not path.is_relative_to(root):
        return None
    return path


def validate_post_summary(ref, summary):
    if not isinstance(summary, dict):
        raise DomainError('REVIEW_SUMMARY_INVALID', 'A post summary must be an object.', 400)
    bad = sorted(key for key, kind in POST_SUMMARY.items() if type(summary.get(key)) is not kind
                 or (key in POST_TEXT and not summary[key].strip()))
    if bad:
        raise DomainError('REVIEW_SUMMARY_INVALID', 'Missing or mistyped post summary fields: ' + ', '.join(bad), 400,
                          details={'fields': bad})
    if any(Path(summary[key]).is_absolute() or _resolve(summary[key]) is None for key in POST_REFS):
        raise DomainError('REVIEW_REF_INVALID', 'bundle_manifest and asset_root must be repo-relative paths inside the repository.', 400)
    if ref != f"social/{summary['edition_slug']}/{summary['post_id']}":
        raise DomainError('REVIEW_REF_INVALID', 'A post ref must be social/<edition_slug>/<post_id>.', 400)


def post_candidate_sha256(summary):
    """The bound content hash of the post's production bundle, or None when it cannot be prepared."""
    try:
        manifest_path, root = _resolve(summary['bundle_manifest']), _resolve(summary['asset_root'])
        if manifest_path is None or root is None or not manifest_path.is_file() or not root.is_dir():
            return None
        digest = prepare(json.loads(manifest_path.read_text(encoding='utf-8')), root)['candidate_sha256']
    except Exception:  # any unreadable or invalid bundle is unbound content: fail closed
        return None
    return digest if isinstance(digest, str) and re.fullmatch(r'[0-9a-f]{64}', digest) else None


def queue(kind, ref, sha256, summary):
    """Queue one post (kind is always 'post') and approve it at once if it passes every automatic check.

    Queueing a still-pending item again takes the new summary and checks it again; a rejected item stays rejected."""
    if kind != 'post':
        raise ValueError(f'Only post items are queued, not {kind!r}')
    if not re.fullmatch(r'[0-9a-f]{64}', sha256 or ''):
        raise DomainError('REVIEW_HASH_INVALID', 'sha256 must be 64 lowercase hex characters.', 400)
    validate_post_summary(ref, summary)
    if post_candidate_sha256(summary) != sha256:
        raise DomainError('REVIEW_HASH_INVALID', 'sha256 must equal the prepared bundle candidate_sha256 now.', 400)
    with transaction.atomic():
        item, created = ReviewItem.objects.select_for_update().get_or_create(
            kind=kind, ref=ref, sha256=sha256, defaults={'summary': summary})
        if created:
            for old in ReviewItem.objects.filter(kind=kind, ref=ref, status__in=('pending', 'approved')).exclude(pk=item.pk):
                if (old.summary or {}).get('receipt'):
                    continue  # it was uploaded: keep the record of that
                old.status, old.standing, old.decision_note, old.decided_at = 'rejected', False, 'superseded', timezone.now()
                old.save(update_fields=['status', 'standing', 'decision_note', 'decided_at'])
                audit(None, 'review.decided', old, {'decision': 'rejected', 'superseded_by': str(item.pk), 'kind': kind, 'ref': ref})
        if item.status == 'pending':
            item.summary = summary
            fields = ['summary']
            if not auto_checks(item):
                item.status, item.standing, item.decided_at = 'approved', True, timezone.now()
                fields += ['status', 'standing', 'decided_at']
                audit(None, 'review.decided', item, {'decision': 'approved', 'standing': True, 'kind': kind, 'ref': ref})
            item.save(update_fields=fields)
    return item
