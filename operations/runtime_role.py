"""Least-privilege runtime database role (Task A5).

The web service's pooled connection runs as ``maison_app``: it reads and
writes rows in ``public`` but cannot create, alter or drop schema objects.
Migrations keep running as the owner role over the direct endpoint
(``MAISON_DATABASE_ROLE=direct``). The role itself, and its password, are
created by SQL as the owner (S30); nothing here handles a password.
"""
import re

# Neon grants this role to roles made in the console/API (S30). Patched in tests.
NEON_SUPERUSER = 'neon_superuser'
OWNER_FLAGS = ('superuser', 'create_role', 'create_database', 'neon_superuser_member',
               'database_owner', 'database_create', 'schema_create', 'owns_public_objects')
# The same database-scoped limits configure_database_timeouts sets for the owner:
# pooled sessions cannot pass startup options, so the runtime role needs them too.
ROLE_TIMEOUTS = (('statement_timeout', '5s'), ('lock_timeout', '2s'), ('idle_in_transaction_session_timeout', '10s'))
_ROLE_NAME = re.compile(r'^[a-z_][a-z0-9_]{0,62}$')


def quote_ident(name):
    return '"' + str(name).replace('"', '""') + '"'


def validate_role_name(role):
    if not isinstance(role, str) or not _ROLE_NAME.fullmatch(role):
        raise ValueError('Role names are 1-63 lowercase letters, digits or underscores.')
    return role


def grant_statements(role, *, database, owner):
    """Grants for ``role``; default privileges follow tables the migration ``owner`` creates later (S29)."""
    r, d, o = quote_ident(validate_role_name(role)), quote_ident(database), quote_ident(owner)
    return [
        f'GRANT CONNECT ON DATABASE {d} TO {r}',
        f'GRANT USAGE ON SCHEMA public TO {r}',
        f'REVOKE CREATE ON SCHEMA public FROM {r}',
        f'GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {r}',
        f'GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {r}',
        f'ALTER DEFAULT PRIVILEGES FOR ROLE {o} IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {r}',
        f'ALTER DEFAULT PRIVILEGES FOR ROLE {o} IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO {r}',
    ]


def timeout_statements(role, *, database):
    r, d = quote_ident(validate_role_name(role)), quote_ident(database)
    return [f"ALTER ROLE {r} IN DATABASE {d} SET {key} TO '{value}'" for key, value in ROLE_TIMEOUTS]


_REPORT_SQL = """
SELECT r.rolname, r.rolsuper, r.rolcreaterole, r.rolcreatedb,
  EXISTS (SELECT 1 FROM pg_roles s WHERE s.rolname = %s AND pg_has_role(r.oid, s.oid, 'MEMBER')),
  EXISTS (SELECT 1 FROM pg_database d WHERE d.datname = current_database() AND pg_has_role(r.oid, d.datdba, 'MEMBER')),
  has_database_privilege(r.oid, current_database(), 'CREATE'),
  has_schema_privilege(r.oid, 'public', 'CREATE'),
  EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
          WHERE n.nspname = 'public' AND pg_has_role(r.oid, c.relowner, 'MEMBER'))
FROM pg_roles r WHERE r.rolname = COALESCE(%s, current_user)
"""


def runtime_role_report(connection, role=None):
    """Owner-level facts for ``role`` (default: the connection's current_user).

    ``connection`` is a Django connection or a psycopg connection. Membership
    checks are recursive (``MEMBER``), so belonging to the owner role or to
    ``neon_superuser`` counts as owning.
    """
    with connection.cursor() as cursor:
        cursor.execute(_REPORT_SQL, [NEON_SUPERUSER, role])
        row = cursor.fetchone()
    if row is None:
        raise LookupError('Database role not found.')
    report = {'role': row[0], **dict(zip(OWNER_FLAGS, (bool(value) for value in row[1:])))}
    report['is_owner'] = any(report[flag] for flag in OWNER_FLAGS)
    return report


def runtime_role_is_owner(connection):
    """True when current_user can change the schema or administer the cluster.

    Covers table/schema ownership, CREATE on ``public`` or the database,
    superuser, CREATEROLE, CREATEDB and ``neon_superuser`` membership (S30).
    """
    return runtime_role_report(connection)['is_owner']


def other_connectable_databases(connection, role):
    """Other databases ``role`` may CONNECT to (normally through PUBLIC)."""
    with connection.cursor() as cursor:
        cursor.execute("""SELECT datname FROM pg_database WHERE datallowconn AND NOT datistemplate
            AND datname <> current_database() AND has_database_privilege(%s, oid, 'CONNECT') ORDER BY datname""", [role])
        return [name for (name,) in cursor.fetchall()]
