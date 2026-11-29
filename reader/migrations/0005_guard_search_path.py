from django.db import migrations

# Task A5 fix round 1 (root ruling): pin search_path on this app's PL/pgSQL guard and trigger functions so a
# session's temporary table can never shadow the unqualified tables they read. pg_temp is listed last on purpose:
# when it is omitted, PostgreSQL searches the temporary schema first for relations.
FUNCTIONS = ['maison_download_license_guard']
SQL = ''.join(f'ALTER FUNCTION public.{name}() SET search_path = pg_catalog, public, pg_temp;' for name in FUNCTIONS)
REVERSE = ''.join(f'ALTER FUNCTION public.{name}() RESET search_path;' for name in FUNCTIONS)


class Migration(migrations.Migration):

    dependencies = [
        ("reader", "0004_private_keyset_indexes"),
    ]

    operations = [migrations.RunSQL(SQL, REVERSE)]
