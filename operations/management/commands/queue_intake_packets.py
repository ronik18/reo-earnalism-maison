"""Queue the committed intake packets on the Monday review page of the database this runs against (production).

The intake commands queue what they write into the developer's own database; production only receives the packet files
by deployment. Run `python manage.py queue_intake_packets` there (a Render one-off job). For every library/intake/<slug>/
packet it queues, idempotently and bound to each file's current sha256 (operations.review.queue):
the clearance draft (kind 'clearance') unless the record is already owner-approved in the file, cover_provenance.json
(kind 'cover'), and for a translation manifest.json and translation.json (kind 'edition') unless that edition is
already live (its labels were applied at import; an edition item gates nothing, so it would be informational only).
It also queues each audio clearance record docs/evidence/audiovisual-clearance-<slug>-*.json whose status is exactly
DRAFT_PENDING_OWNER_APPROVAL with owner_approval null (kind 'clearance', summary {edition_slug, title}); its approval
on the Monday page, bound to the file hash, is what attach_audiovisual_audio stage reads (monday_audio_approval, D8).
Never writes files.
"""
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from core.api import DomainError
from operations import review
from operations.models import ReviewItem


def _json(path):
    try:
        value = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return value if isinstance(value, dict) else None


class Command(BaseCommand):
    help = 'Queue committed library/intake packets (clearance, cover, translation edition files) for owner review.'

    def add_arguments(self, parser):
        parser.add_argument('--slug', action='append', default=[], help='Only this packet (repeatable).')
        parser.add_argument('--dry-run', action='store_true', help='Report only; queue nothing.')

    def handle(self, *args, **o):
        root = Path(settings.BASE_DIR)
        intake = root / 'library' / 'intake'
        folders = sorted(p for p in intake.glob('*/') if (p / 'manifest.json').is_file()) if intake.is_dir() else []
        wanted = set(o['slug'])
        unknown = wanted - {p.name for p in folders}
        if unknown:
            raise CommandError(f"PACKET_NOT_FOUND: {', '.join(sorted(unknown))}")
        for folder in folders:
            if wanted and folder.name not in wanted:
                continue
            self._packet(root, folder, o['dry_run'])
        self._audio_records(root, wanted, o['dry_run'])

    @staticmethod
    def _edition_live(edition_slug):
        from library.models import Edition
        return Edition.objects.filter(slug=edition_slug, live_revision__isnull=False).exists()

    @staticmethod
    def _audio_title(root, slug, doc):
        """The Monday-page line, from the record itself: '<title>: Listen, narration only (no background score), <mm:ss>,
        score <s>, takes <prefix12>' when dry_narration is true and narration_only_release is present, else
        '<title>: Listen audio, <mm:ss>, score <s>, takes <prefix12>'."""
        manifest = _json(root / 'library' / 'intake' / slug / 'manifest.json') or {}
        title = (manifest.get('edition') or {}).get('title') or slug
        timing = _json(root / 'production' / 'audiovisual' / slug / 'maison' / 'bundle' / 'timing.json') or {}
        units = [u for u in ((timing.get('provenance') or {}).get('units') or {}).values() if isinstance(u, dict)]
        durations = [u.get('mp3_duration_ms') for u in units]
        # The duration is stated only when the committed bundle is exactly the record's audio.
        if (units and all(isinstance(d, int) and not isinstance(d, bool) for d in durations)
                and sorted(u.get('mp3_sha256') or '' for u in units) == sorted(doc.get('audio_sha256') or [])):
            seconds = round(sum(durations) / 1000)
            length = f'{seconds // 60}:{seconds % 60:02d}'
        else:
            length = 'duration not on file'
        jobs = [j for j in ((doc.get('narration_only_release') or {}).get('jobs') or []) if isinstance(j, dict)]
        score = '/'.join(str(j.get('score')) for j in jobs) or '?'
        takes = '/'.join(str(j.get('takes_set_sha256') or '')[:12] for j in jobs) or '?'
        release = doc.get('narration_only_release')
        label = ('Listen, narration only (no background score)'
                 if doc.get('dry_narration') is True and isinstance(release, dict) and release else 'Listen audio')
        return f'{title}: {label}, {length}, score {score}, takes {takes}'

    @staticmethod
    def _is_audio_record(doc):
        """An audio (Listen) record: formats include audio, and neither formats nor kind show video or film."""
        formats = doc.get('formats') if isinstance(doc.get('formats'), list) else []
        kind = str(doc.get('kind') or '').lower()
        return 'audio' in formats and not {'video', 'film'} & set(formats) and kind not in ('video', 'film')

    def _audio_records(self, root, wanted, dry_run):
        from operations.management.commands.attach_audiovisual_audio import EVIDENCE_SCHEMA, MONDAY_PENDING
        for path in sorted((root / 'docs' / 'evidence').glob('audiovisual-clearance-*.json')):
            doc = _json(path) or {}
            slug = doc.get('edition_slug')
            if not isinstance(slug, str) or not slug or not path.name.startswith(f'audiovisual-clearance-{slug}-'):
                continue
            if wanted and slug not in wanted:
                continue
            if not self._is_audio_record(doc):
                self.stdout.write(f'{slug}: {path.name} skipped (not an audio record)')
                continue
            if (doc.get('schema') != EVIDENCE_SCHEMA or doc.get('status') != MONDAY_PENDING
                    or doc.get('owner_approval') is not None):
                self.stdout.write(f'{slug}: audio clearance {path.name} skipped (not pending owner approval)')
                continue
            self._queue(slug, [('clearance', path)], {'edition_slug': slug, 'title': self._audio_title(root, slug, doc)}, dry_run)

    def _packet(self, root, folder, dry_run):
        slug = folder.name
        manifest = _json(folder / 'manifest.json') or {}
        edition = manifest.get('edition') or {}
        summary = {'edition_slug': edition.get('slug') or slug, 'title': edition.get('title') or slug}
        clearance = root / 'docs' / 'evidence' / f'publication-clearance-{slug}-draft.json'
        entries = []
        approved_in_file = False
        if clearance.is_file():
            record = _json(clearance) or {}
            approval = record.get('approval') or {}
            if (record.get('status') == 'OWNER_APPROVED' and approval.get('approved') is True
                    and not approval.get('still_required')):
                approved_in_file = True
                self.stdout.write(f'{slug}: clearance skipped (already owner-approved in the file)')
            else:
                entries.append(('clearance', clearance))
        else:
            cited = [r for r in ((manifest.get('provenance') or {}).get('rights_evidence_refs') or [])
                     if isinstance(r, str) and 'publication-clearance' in r]
            self.stdout.write(f'{slug}: clearance skipped (no draft record; manifest cites {", ".join(cited) or "no clearance file"})')
        if approved_in_file:
            self.stdout.write(f'{slug}: skipped: clearance approved in file')
        elif (folder / 'cover_provenance.json').is_file():
            entries.append(('cover', folder / 'cover_provenance.json'))
        else:
            self.stdout.write(f'{slug}: cover skipped (no cover_provenance.json)')
        if (folder / 'translation.json').is_file():  # a plain source packet's manifest is not an edition review item
            if self._edition_live(summary['edition_slug']):
                # Informational only: a live translation's labels were applied at its import and no edition item
                # gates anything afterwards, so a rejection could be misread as holding the edition. Not queued.
                self.stdout.write(f'{slug}: edition files skipped (informational: the edition is already live)')
            else:
                entries += [('edition', folder / 'manifest.json'), ('edition', folder / 'translation.json')]
        self._queue(slug, entries, summary, dry_run)

    def _queue(self, slug, entries, summary, dry_run):
        for kind, path in entries:
            try:
                ref = review.review_ref(path)
                sha = review.file_sha256(ref)
                if ReviewItem.objects.filter(kind=kind, ref=ref, sha256=sha).exists():
                    self.stdout.write(f'{slug}: {kind} {ref} already queued')
                elif dry_run:
                    self.stdout.write(f'{slug}: {kind} {ref} would queue')
                else:
                    review.queue(kind, ref, sha, summary)
                    self.stdout.write(f'{slug}: {kind} {ref} queued')
            except DomainError as error:
                self.stdout.write(f'{slug}: {kind} {path.name} skipped ({error.code})')
