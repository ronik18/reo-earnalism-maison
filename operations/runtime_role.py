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
# Predefined roles that reach the server's files or programs, all data, or other
# sessions. Membership in any of them, directly or through other roles
# (NOINHERIT or not), counts as owner-level access.
PRIVILEGED_PREDEFINED_ROLES = ('pg_execute_server_program', 'pg_read_server_files', 'pg_write_server_files',
                               'pg_write_all_data', 'pg_read_all_data', 'pg_signal_backend')
# Every flag is evaluated over the role and every role it is a member of
# (pg_has_role ... 'MEMBER': it can SET ROLE to it or inherits it).
#   superuser / create_role / create_database: SUPERUSER, CREATEROLE, CREATEDB on any such role
#   neon_superuser_member, privileged_role_member: membership in NEON_SUPERUSER / PRIVILEGED_PREDEFINED_ROLES
#   database_owner, database_create: owns the current database / CREATE on it
#   schema_create: CREATE on any non-system schema; owns_schema: owns any non-system schema
#   owns_public_objects: owns a relation, function or type in public
#   has_temp: TEMPORARY on the current database (a temp table can shadow the
#     unqualified tables guard functions read)
OWNER_FLAGS = ('superuser', 'create_role', 'create_database', 'neon_superuser_member', 'privileged_role_member',
               'database_owner', 'database_create', 'schema_create', 'owns_schema', 'owns_public_objects', 'has_temp')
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
        # TEMP lets a session shadow the unqualified tables guard functions read (fix round 1).
        f'REVOKE TEMPORARY ON DATABASE {d} FROM PUBLIC',
        f'REVOKE TEMPORARY ON DATABASE {d} FROM {r}',
    ]


def timeout_statements(role, *, database):
    r, d = quote_ident(validate_role_name(role)), quote_ident(database)
    return [f"ALTER ROLE {r} IN DATABASE {d} SET {key} TO '{value}'" for key, value in ROLE_TIMEOUTS]


_SYSTEM_SCHEMA = "n.nspname NOT IN ('pg_catalog','information_schema') AND n.nspname !~ '^pg_(toast|temp_|toast_temp_)'"
_REPORT_SQL = f"""
WITH r AS (SELECT oid, rolname FROM pg_roles WHERE rolname = COALESCE(%s, current_user)),
     m AS (SELECT x.* FROM pg_roles x, r WHERE pg_has_role(r.oid, x.oid, 'MEMBER'))
SELECT r.rolname,
  EXISTS (SELECT 1 FROM m WHERE m.rolsuper),
  EXISTS (SELECT 1 FROM m WHERE m.rolcreaterole),
  EXISTS (SELECT 1 FROM m WHERE m.rolcreatedb),
  EXISTS (SELECT 1 FROM m WHERE m.rolname = %s),
  EXISTS (SELECT 1 FROM m WHERE m.rolname = ANY(%s)),
  EXISTS (SELECT 1 FROM pg_database d WHERE d.datname = current_database() AND pg_has_role(r.oid, d.datdba, 'MEMBER')),
  has_database_privilege(r.oid, current_database(), 'CREATE'),
  EXISTS (SELECT 1 FROM pg_namespace n WHERE {_SYSTEM_SCHEMA} AND has_schema_privilege(r.oid, n.oid, 'CREATE')),
  EXISTS (SELECT 1 FROM pg_namespace n WHERE {_SYSTEM_SCHEMA} AND pg_has_role(r.oid, n.nspowner, 'MEMBER')),
  EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
          WHERE n.nspname = 'public' AND pg_has_role(r.oid, c.relowner, 'MEMBER'))
   OR EXISTS (SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
          WHERE n.nspname = 'public' AND pg_has_role(r.oid, p.proowner, 'MEMBER'))
   OR EXISTS (SELECT 1 FROM pg_type t JOIN pg_namespace n ON n.oid = t.typnamespace
          WHERE n.nspname = 'public' AND t.typrelid = 0 AND pg_has_role(r.oid, t.typowner, 'MEMBER')),
  has_database_privilege(r.oid, current_database(), 'TEMPORARY')
FROM r
"""


def runtime_role_report(connection, role=None):
    """Owner-level facts for ``role`` (default: the connection's current_user).

    ``connection`` is a Django connection or a psycopg connection. Membership
    checks are recursive (``MEMBER``), so belonging to the owner role or to
    ``neon_superuser`` counts as owning.
    """
    with connection.cursor() as cursor:
        cursor.execute(_REPORT_SQL, [role, NEON_SUPERUSER, list(PRIVILEGED_PREDEFINED_ROLES)])
        row = cursor.fetchone()
    if row is None:
        raise LookupError('Database role not found.')
    if any(value is None for value in row):
        raise ValueError('Runtime role check returned an unknown value.')  # never fail open
    report = {'role': row[0], **dict(zip(OWNER_FLAGS, (bool(value) for value in row[1:])))}
    report['is_owner'] = any(report[flag] for flag in OWNER_FLAGS)
    return report


def runtime_role_is_owner(connection):
    """True when current_user can change the schema or administer the cluster.

    Covers every flag in ``OWNER_FLAGS`` over the role and all roles it is a
    member of: superuser, CREATEROLE, CREATEDB, ``neon_superuser`` (S30) and
    privileged predefined roles, database/schema/object ownership, CREATE on
    the database or any schema, and TEMPORARY on the database.
    """
    return runtime_role_report(connection)['is_owner']


def other_connectable_databases(connection, role):
    """Other databases ``role`` may CONNECT to (normally through PUBLIC)."""
    with connection.cursor() as cursor:
        cursor.execute("""SELECT datname FROM pg_database WHERE datallowconn AND NOT datistemplate
            AND datname <> current_database() AND has_database_privilege(%s, oid, 'CONNECT') ORDER BY datname""", [role])
        return [name for (name,) in cursor.fetchall()]
