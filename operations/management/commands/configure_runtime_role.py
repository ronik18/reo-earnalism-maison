"""Grant the least-privilege runtime role its data access (Task A5).

Run as the migration owner over the direct endpoint:
``env MAISON_DATABASE_ROLE=direct python manage.py configure_runtime_role --role maison_app --print|--apply``.
The role must already exist, created by SQL as the owner (never in the console,
which may add neon_superuser). This command never creates roles or handles passwords.
"""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection, transaction

from operations import runtime_role


class Command(BaseCommand):
    help = 'Print or apply the grants that let a runtime role read/write app rows without schema rights.'

    def add_arguments(self, parser):
        parser.add_argument('--role', required=True)
        mode = parser.add_mutually_exclusive_group(required=True)
        mode.add_argument('--apply', action='store_true')
        mode.add_argument('--print', action='store_true', dest='print_only')

    def handle(self, *args, role, apply, print_only, **options):
        if settings.DATABASE_CONNECTION_ROLE != 'direct' or '-pooler.' in (connection.settings_dict['HOST'] or ''):
            raise CommandError('Use MAISON_DATABASE_ROLE=direct and the unpooled (owner) database URL.')
        try:
            runtime_role.validate_role_name(role)
        except ValueError as exc:
            raise CommandError(str(exc)) from exc
        with connection.cursor() as cursor:
            cursor.execute('SELECT current_user, current_database()')
            owner, database = cursor.fetchone()
            cursor.execute('SELECT 1 FROM pg_roles WHERE rolname = %s', [role])
            exists = cursor.fetchone() is not None
            cursor.execute("""SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = 'public' AND c.relkind IN ('r','p','S','v','m') AND NOT pg_has_role(current_user, c.relowner, 'MEMBER')""")
            foreign_objects = cursor.fetchone()[0]
        if role == owner:
            raise CommandError(f'{role} is the current (owner) role; the runtime role must be a separate role.')
        statements = runtime_role.grant_statements(role, database=database, owner=owner) + \
            runtime_role.timeout_statements(role, database=database)
        if print_only:
            if not exists:
                self.stdout.write(f'-- {role} does not exist yet: create it by SQL as {owner} first.')
            self.stdout.write('\n'.join(f'{statement};' for statement in statements))
            return
        if not exists:
            raise CommandError(f'Role {role} does not exist. Create it by SQL as {owner} first (password in Neon/Render only).')
        try:
            with transaction.atomic():
                with connection.cursor() as cursor:
                    for statement in statements:
                        cursor.execute(statement)
        except DatabaseError as exc:
            raise CommandError(f'Nothing was changed: {exc}'.strip() + f' Likely cause: {role} was not created by {owner} '
                               f'(ALTER ROLE needs ADMIN on it); recreate it by SQL as {owner}.') from exc
        report = runtime_role.runtime_role_report(connection, role)
        if report['is_owner']:
            flags = ', '.join(flag for flag in runtime_role.OWNER_FLAGS if report[flag])
            raise CommandError(f'Grants applied, but {role} still has owner-level access: {flags}. '
                               'Recreate it by SQL without these attributes/memberships.')
        if foreign_objects:
            self.stderr.write(f'Warning: {foreign_objects} public objects are not owned by {owner}; grants on them may be missing.')
        others = runtime_role.other_connectable_databases(connection, role)
        if others:
            self.stderr.write(f'Note: {role} can also CONNECT to {", ".join(others)} (through PUBLIC); '
                              'it has no table grants there. Revoke CONNECT from PUBLIC on those databases if they hold data.')
        self.stdout.write(self.style.SUCCESS(
            f'{role}: data grants on {database}.public applied; default privileges follow tables created by {owner}; '
            f'TEMPORARY revoked from PUBLIC and {role}; timeouts 5s/2s/10s set; runtime_role_is_owner=false.'))
