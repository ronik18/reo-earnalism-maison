"""Least-privilege runtime role (Task A5) on real PostgreSQL.

Roles are cluster-wide, so every role here is named after the test database
(S29) and dropped in teardown. Grants for the connect-as-role tests are
committed through a separate autocommit owner connection; the command tests
run inside the TestCase transaction and roll back.
"""
import io
import re
import secrets
from contextlib import contextmanager
from unittest import SkipTest
from unittest.mock import patch

import psycopg
from psycopg import errors
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import TestCase, override_settings

from operations import runtime_role


def _connect(user=None, password=None, autocommit=True):
    db = connection.settings_dict
    return psycopg.connect(host=db['HOST'] or '127.0.0.1', port=db['PORT'] or 5432, dbname=db['NAME'],
                           user=user or db['USER'], password=password if user else (db['PASSWORD'] or None),
                           sslmode='disable', connect_timeout=3, autocommit=autocommit)


def _role_name(suffix):
    base = re.sub(r'[^a-z0-9_]', '_', connection.settings_dict['NAME'].lower())
    return f'{base}_{suffix}'[:63]


def _drop_role(cursor, role):
    cursor.execute('SELECT 1 FROM pg_roles WHERE rolname = %s', [role])
    if cursor.fetchone():
        ident = runtime_role.quote_ident(role)
        cursor.execute(f'DROP OWNED BY {ident}')
        cursor.execute(f'DROP ROLE {ident}')


@override_settings(DATABASE_CONNECTION_ROLE='direct')
class RuntimeRoleTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app_role, cls.bare_role = _role_name('app'), _role_name('ungranted')
        cls.password = secrets.token_urlsafe(24)  # test-only, never stored
        with _connect() as owner, owner.cursor() as cursor:
            cursor.execute('SELECT current_user, current_database(), rolsuper OR rolcreaterole FROM pg_roles WHERE rolname = current_user')
            cls.owner, cls.database, can_create_roles = cursor.fetchone()
            if not can_create_roles:
                raise SkipTest(f'Test user {cls.owner} lacks CREATEROLE; runtime-role tests need it (CI user maison is superuser).')
            for role in (cls.app_role, cls.bare_role):
                _drop_role(cursor, role)  # a crashed earlier run of the same test database
                cursor.execute(f"CREATE ROLE {runtime_role.quote_ident(role)} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD '{cls.password}'")
            for statement in runtime_role.grant_statements(cls.app_role, database=cls.database, owner=cls.owner):
                cursor.execute(statement)
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        with _connect() as owner, owner.cursor() as cursor:
            for role in (cls.app_role, cls.bare_role):
                _drop_role(cursor, role)

    @contextmanager
    def as_app(self):
        with _connect(self.app_role, self.password, autocommit=False) as conn:
            try:
                yield conn
            finally:
                conn.rollback()

    def run_command(self, *args):
        out, err = io.StringIO(), io.StringIO()
        call_command('configure_runtime_role', *args, stdout=out, stderr=err)
        return out.getvalue() + err.getvalue()

    # Statements -----------------------------------------------------------
    def test_grant_statements_are_ordered_and_scoped_to_the_owner(self):
        statements = runtime_role.grant_statements('maison_app', database='maison', owner='neondb_owner')
        self.assertEqual(statements, [
            'GRANT CONNECT ON DATABASE "maison" TO "maison_app"',
            'GRANT USAGE ON SCHEMA public TO "maison_app"',
            'REVOKE CREATE ON SCHEMA public FROM "maison_app"',
            'GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO "maison_app"',
            'GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO "maison_app"',
            'ALTER DEFAULT PRIVILEGES FOR ROLE "neondb_owner" IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO "maison_app"',
            'ALTER DEFAULT PRIVILEGES FOR ROLE "neondb_owner" IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO "maison_app"',
            'REVOKE TEMPORARY ON DATABASE "maison" FROM PUBLIC',
            'REVOKE TEMPORARY ON DATABASE "maison" FROM "maison_app"',
        ])
        self.assertFalse(any('PASSWORD' in s.upper() for s in statements))

    def test_role_names_are_validated(self):
        for bad in ['Maison_App', 'maison-app', 'x;DROP ROLE y', '', 'a' * 64]:
            with self.subTest(role=bad), self.assertRaises(ValueError):
                runtime_role.grant_statements(bad, database='maison', owner='owner')

    # Connecting as the runtime role --------------------------------------
    def test_runtime_role_can_read_write_rows(self):
        with self.as_app() as conn, conn.cursor() as cursor:
            cursor.execute("INSERT INTO django_content_type (app_label, model) VALUES ('a5_probe', 'row') RETURNING id")
            row_id = cursor.fetchone()[0]
            cursor.execute("UPDATE django_content_type SET model = 'row2' WHERE id = %s", [row_id])
            cursor.execute('SELECT model FROM django_content_type WHERE id = %s', [row_id])
            self.assertEqual(cursor.fetchone()[0], 'row2')
            cursor.execute('DELETE FROM django_content_type WHERE id = %s', [row_id])
            self.assertEqual(cursor.rowcount, 1)
            cursor.execute('SELECT count(*) FROM django_migrations')
            self.assertGreater(cursor.fetchone()[0], 0)

    def test_runtime_role_cannot_create_or_alter(self):
        attempts = [
            'CREATE TABLE public.a5_forbidden (id int)',
            'CREATE SCHEMA a5_forbidden',
            'ALTER TABLE django_content_type ADD COLUMN a5_forbidden int',
            'DROP TABLE django_migrations',
            'TRUNCATE django_content_type',
            'CREATE INDEX a5_forbidden ON django_content_type (model)',
            'ALTER TABLE django_migrations RENAME TO a5_forbidden',
            'CREATE VIEW public.a5_forbidden AS SELECT 1',
            'CREATE SEQUENCE public.a5_forbidden',
            'CREATE TEMP TABLE a5_forbidden (id int)',
            'CREATE TEMP TABLE maison_payment (LIKE public.maison_payment)',
        ]
        for statement in attempts:
            with self.subTest(statement=statement), self.as_app() as conn, conn.cursor() as cursor:
                with self.assertRaises((errors.InsufficientPrivilege, errors.WrongObjectType)):
                    cursor.execute(statement)
        with self.as_app() as conn, conn.cursor() as cursor:  # no grant option: a re-grant is a no-op
            cursor.execute("SELECT relacl::text FROM pg_class WHERE oid = 'django_migrations'::regclass")
            before = cursor.fetchone()[0]
            cursor.execute('GRANT SELECT ON django_migrations TO PUBLIC')
            cursor.execute("SELECT relacl::text FROM pg_class WHERE oid = 'django_migrations'::regclass")
            self.assertEqual(cursor.fetchone()[0], before)

    def test_default_privileges_follow_new_owner_tables(self):
        table = _role_name('probe')
        ident = runtime_role.quote_ident(table)
        with _connect() as owner, owner.cursor() as cursor:
            cursor.execute(f'CREATE TABLE public.{ident} (id bigint GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY, v text)')
        try:
            with self.as_app() as conn, conn.cursor() as cursor:
                cursor.execute(f"INSERT INTO public.{ident} (v) VALUES ('new-table') RETURNING id")
                self.assertIsNotNone(cursor.fetchone()[0])
                cursor.execute(f'SELECT v FROM public.{ident}')
                self.assertEqual(cursor.fetchone()[0], 'new-table')
        finally:
            with _connect() as owner, owner.cursor() as cursor:
                cursor.execute(f'DROP TABLE public.{ident}')

    def test_runtime_role_is_owner_detects_owner(self):
        self.assertTrue(runtime_role.runtime_role_is_owner(connection))
        with self.as_app() as conn:
            self.assertFalse(runtime_role.runtime_role_is_owner(conn))
            report = runtime_role.runtime_role_report(conn)
        self.assertEqual(report['role'], self.app_role)
        self.assertFalse(any(report[flag] for flag in runtime_role.OWNER_FLAGS))

    def test_owner_like_attributes_are_detected(self):
        q = lambda suffix: runtime_role.quote_ident(_role_name(suffix))
        fake_neon = _role_name('neon_su')
        direct = {'su': 'SUPERUSER', 'cr': 'CREATEROLE', 'cd': 'CREATEDB'}
        expected = {'su': 'superuser', 'cr': 'create_role', 'cd': 'create_database', 'ns': 'neon_superuser_member',
                    'own': 'owns_public_objects', 'fn': 'owns_public_objects', 'sch': 'schema_create',
                    'osch': 'owns_schema', 'dbc': 'database_create', 'tmp': 'has_temp',
                    # transitive: NOINHERIT members (SET ROLE is enough), and a two-level chain
                    'msu': 'superuser', 'mcr': 'create_role', 'mcd': 'create_database', 'chain': 'superuser'}
        expected.update({f'p{i}': 'privileged_role_member' for i in range(len(runtime_role.PRIVILEGED_PREDEFINED_ROLES))})
        with connection.cursor() as cursor:  # rolled back with the test transaction
            for suffix in [*expected, 'mid']:
                cursor.execute(f'CREATE ROLE {q(suffix)} NOLOGIN NOINHERIT {direct.get(suffix, "")}')
            cursor.execute(f'CREATE ROLE {runtime_role.quote_ident(fake_neon)} NOLOGIN')
            cursor.execute(f'GRANT {runtime_role.quote_ident(fake_neon)} TO {q("ns")}')
            for member, target in [('msu', 'su'), ('mcr', 'cr'), ('mcd', 'cd'), ('mid', 'su'), ('chain', 'mid')]:
                cursor.execute(f'GRANT {q(target)} TO {q(member)}')
            for i, predefined in enumerate(runtime_role.PRIVILEGED_PREDEFINED_ROLES):
                cursor.execute(f'GRANT {predefined} TO {q(f"p{i}")}')
            cursor.execute(f'ALTER TABLE django_content_type OWNER TO {q("own")}')
            cursor.execute(f'CREATE FUNCTION public.a5_probe_fn() RETURNS int LANGUAGE sql AS $$ SELECT 1 $$')
            cursor.execute(f'ALTER FUNCTION public.a5_probe_fn() OWNER TO {q("fn")}')
            cursor.execute(f'GRANT CREATE ON SCHEMA public TO {q("sch")}')
            cursor.execute(f'CREATE SCHEMA a5_probe_schema AUTHORIZATION {q("osch")}')
            cursor.execute(f'GRANT CREATE ON DATABASE {runtime_role.quote_ident(self.database)} TO {q("dbc")}')
            cursor.execute(f'GRANT TEMPORARY ON DATABASE {runtime_role.quote_ident(self.database)} TO {q("tmp")}')
        with patch.object(runtime_role, 'NEON_SUPERUSER', fake_neon):
            for suffix, flag in expected.items():
                with self.subTest(role=suffix, flag=flag):
                    report = runtime_role.runtime_role_report(connection, _role_name(suffix))
                    self.assertTrue(report[flag], report)
                    self.assertTrue(report['is_owner'])
            self.assertFalse(runtime_role.runtime_role_report(connection, self.app_role)['is_owner'])

    def test_unknown_value_fails_closed(self):
        class Cursor:
            def __enter__(self): return self
            def __exit__(self, *exc): return False
            def execute(self, *args): pass
            def fetchone(self): return ('maison_app', *([False] * (len(runtime_role.OWNER_FLAGS) - 1)), None)
        class Conn:
            def cursor(self): return Cursor()
        with self.assertRaises(ValueError):
            runtime_role.runtime_role_is_owner(Conn())

    # Guard functions (search_path pinned) -----------------------------------
    def test_guard_functions_pin_search_path(self):
        with connection.cursor() as cursor:
            cursor.execute("""SELECT p.proname, p.proconfig FROM pg_proc p JOIN pg_language l ON l.oid = p.prolang
                JOIN pg_namespace n ON n.oid = p.pronamespace WHERE l.lanname = 'plpgsql' AND n.nspname = 'public'""")
            rows = cursor.fetchall()
        self.assertGreaterEqual(len(rows), 21)
        for name, config in rows:
            with self.subTest(function=name):
                self.assertIn('search_path=pg_catalog, public, pg_temp', config or [])

    def shadow_live_revision(self, cursor, edition, revision):
        """As the runtime role (TEMP granted here only), make a temp maison_edition_revision claim the draft is live."""
        cursor.execute(f'GRANT TEMPORARY ON DATABASE {runtime_role.quote_ident(self.database)} TO {runtime_role.quote_ident(self.app_role)}')
        cursor.execute(f'SET LOCAL ROLE {runtime_role.quote_ident(self.app_role)}')
        cursor.execute('CREATE TEMP TABLE maison_edition_revision (LIKE public.maison_edition_revision)')
        cursor.execute('INSERT INTO pg_temp.maison_edition_revision SELECT * FROM public.maison_edition_revision WHERE id = %s', [revision.pk])
        cursor.execute("UPDATE pg_temp.maison_edition_revision SET state = 'live'")
        cursor.execute('UPDATE maison_edition SET live_revision_id = %s WHERE id = %s', [revision.pk, edition.pk])

    def test_temp_table_cannot_change_a_guard_outcome(self):
        import uuid
        from django.db import IntegrityError, transaction
        from library.models import Edition, Revision, Work
        key = uuid.uuid4().hex
        work = Work.objects.create(slug='a5-' + key, title='A5 probe')
        edition = Edition.objects.create(work=work, slug='a5-' + key, locale='en')
        revision = Revision.objects.create(edition=edition, title='A5 draft')  # draft: may not become live
        with self.assertRaises(IntegrityError), transaction.atomic(), connection.cursor() as cursor:
            self.shadow_live_revision(cursor, edition, revision)
        with connection.cursor() as cursor:
            cursor.execute('RESET ROLE')
            cursor.execute("SELECT current_user, live_revision_id FROM maison_edition WHERE id = %s", [edition.pk])
            self.assertEqual(cursor.fetchone(), (self.owner, None))
        # Control: without the pinned search_path the same shadow does change the outcome.
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute('ALTER FUNCTION public.maison_edition_live_guard() RESET search_path')
                self.shadow_live_revision(cursor, edition, revision)
                cursor.execute('SELECT live_revision_id FROM public.maison_edition WHERE id = %s', [edition.pk])
                self.assertEqual(cursor.fetchone()[0], revision.pk)
            transaction.set_rollback(True)
        with connection.cursor() as cursor:
            cursor.execute('RESET ROLE')

    # Command ---------------------------------------------------------------
    def privilege_snapshot(self, role):
        with connection.cursor() as cursor:
            cursor.execute("""SELECT
                (SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                  WHERE n.nspname = 'public' AND c.relkind IN ('r','p','S')
                    AND (has_table_privilege(%s, c.oid, 'SELECT') OR has_table_privilege(%s, c.oid, 'INSERT'))),
                has_schema_privilege(%s, 'public', 'USAGE'),
                (SELECT count(*) FROM pg_default_acl d WHERE d.defaclacl::text LIKE '%%' || %s || '%%'),
                (SELECT count(*) FROM pg_db_role_setting s JOIN pg_roles r ON r.oid = s.setrole WHERE r.rolname = %s)""",
                [role, role, role, role, role])
            return cursor.fetchone()

    def test_print_mode_changes_nothing(self):
        before = self.privilege_snapshot(self.bare_role)
        output = self.run_command('--role', self.bare_role, '--print')
        self.assertEqual(self.privilege_snapshot(self.bare_role), before)
        self.assertEqual(before[0], 0)
        quoted = runtime_role.quote_ident(self.bare_role)
        self.assertIn(f'GRANT CONNECT ON DATABASE {runtime_role.quote_ident(self.database)} TO {quoted}', output)
        self.assertIn(f'ALTER DEFAULT PRIVILEGES FOR ROLE {runtime_role.quote_ident(self.owner)}', output)
        self.assertIn(f"ALTER ROLE {quoted} IN DATABASE", output)

    def test_apply_grants_and_reports_not_owner(self):
        output = self.run_command('--role', self.bare_role, '--apply')
        tables, usage, default_acls, settings_rows = self.privilege_snapshot(self.bare_role)
        self.assertGreater(tables, 0)
        self.assertTrue(usage)
        self.assertEqual(default_acls, 2)
        self.assertEqual(settings_rows, 1)
        self.assertFalse(runtime_role.runtime_role_report(connection, self.bare_role)['is_owner'])
        self.assertIn('runtime_role_is_owner=false', output)
        with connection.cursor() as cursor:
            cursor.execute('SELECT setconfig FROM pg_db_role_setting s JOIN pg_roles r ON r.oid = s.setrole WHERE r.rolname = %s', [self.bare_role])
            self.assertEqual(sorted(cursor.fetchone()[0]), ['idle_in_transaction_session_timeout=10s', 'lock_timeout=2s', 'statement_timeout=5s'])

    def test_apply_refuses_owner_like_target(self):
        with connection.cursor() as cursor:
            cursor.execute(f'ALTER ROLE {runtime_role.quote_ident(self.bare_role)} CREATEDB')
        with self.assertRaisesRegex(CommandError, 'create_database'):
            self.run_command('--role', self.bare_role, '--apply')

    def test_command_refusals(self):
        with self.assertRaisesRegex(CommandError, 'does not exist'):
            self.run_command('--role', _role_name('missing'), '--apply')
        with self.assertRaisesRegex(CommandError, 'current'):
            self.run_command('--role', self.owner, '--apply')
        with self.assertRaises(CommandError):
            self.run_command('--role', 'Bad-Name', '--print')
        with override_settings(DATABASE_CONNECTION_ROLE='pooled'), self.assertRaisesRegex(CommandError, 'direct'):
            self.run_command('--role', self.bare_role, '--print')
        with patch.dict(connection.settings_dict, {'HOST': 'ep-x-pooler.region.neon.tech'}), self.assertRaisesRegex(CommandError, 'direct'):
            self.run_command('--role', self.bare_role, '--apply')

    # Readiness (S31) ---------------------------------------------------------
    def test_readiness_reports_runtime_role_is_owner_without_failing(self):
        result = self.client.get('/api/v1/health/ready', HTTP_X_HEALTH_PROBE=settings.HEALTH_PROBE_SECRET)
        self.assertEqual(result.status_code, 200, result.content)
        self.assertIs(result.json()['runtime_role_is_owner'], True)  # the local test user is the owner
        with patch('operations.views.runtime_role_is_owner', return_value=False):
            result = self.client.get('/api/v1/health/ready', HTTP_X_HEALTH_PROBE=settings.HEALTH_PROBE_SECRET)
            self.assertIs(result.json()['runtime_role_is_owner'], False)
        with patch('operations.views.runtime_role_is_owner', side_effect=RuntimeError('catalog')):
            result = self.client.get('/api/v1/health/ready', HTTP_X_HEALTH_PROBE=settings.HEALTH_PROBE_SECRET)
            self.assertEqual(result.status_code, 200)
            self.assertIsNone(result.json()['runtime_role_is_owner'])
