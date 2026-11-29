"""Clean the committed Weir originals deterministically (no network).

  manage.py intake_figures townsend-routledge [--write]

Reads operations/fixtures/wikisource/townsend-figures/originals and originals.json; without --write only reports,
with --write writes cleaned/p<NNN>.png and cleaned.json.
"""
import json

from django.core.management.base import BaseCommand, CommandError

from operations.intake import figures

BOOKS = {'townsend-routledge': figures.FIGURES_DIR}


class Command(BaseCommand):
    help = 'Clean the committed Weir engravings (grayscale, contrast, median, trim, <=1200 px).'

    def add_arguments(self, parser):
        parser.add_argument('book')
        parser.add_argument('--write', action='store_true')

    def handle(self, *args, **options):
        base = BOOKS.get(options['book'])
        if base is None:
            raise CommandError(f'unknown book {options["book"]!r}; known: {sorted(BOOKS)}')
        try:
            files, document = figures.clean_all(base)
        except figures.FigureError as exc:
            raise CommandError(str(exc)) from exc
        if options['write']:
            folder = base / 'cleaned'
            folder.mkdir(exist_ok=True)
            for name, data in files.items():
                (folder / name).write_bytes(data)
            (base / 'cleaned.json').write_text(json.dumps(document, indent=1, sort_keys=True) + '\n', encoding='utf-8')
        self.stdout.write(json.dumps({'book': options['book'], 'figures': len(files), 'written': options['write']}))
