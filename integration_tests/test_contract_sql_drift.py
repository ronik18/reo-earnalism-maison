"""contracts/database.sql must describe the tables the migrations really create.

The migration is the executed truth. For the two core tables a contract drift
once went unnoticed (defaults, an unnamed count>=0 check), so this test builds
the SQL tables in a scratch schema and compares columns, defaults, identity
and constraints with what the migrations built in ``public``. The badge-emblem
table is compared the same way.
"""
import re
from pathlib import Path

from django.db import connection
from django.test import TransactionTestCase

SQL = (Path(__file__).resolve().parents[1] / 'contracts' / 'database.sql').read_text()
TABLES = ('maison_funnel_daily_count', 'maison_pass_interest', 'maison_track_emblem')
SCHEMA = 'maison_contract_drift'


def _create_table_sql(name):
    match = re.search(r'CREATE TABLE %s \(.*?\n\);' % re.escape(name), SQL, re.S)
    assert match, '%s is missing from contracts/database.sql' % name
    return match.group(0)


def _shape(cursor, schema, table):
    cursor.execute(
        """SELECT a.attname, format_type(a.atttypid, a.atttypmod), a.attnotnull,
                  pg_get_expr(d.adbin, d.adrelid), a.attidentity
           FROM pg_attribute a
           JOIN pg_class c ON c.oid = a.attrelid
           JOIN pg_namespace n ON n.oid = c.relnamespace
           LEFT JOIN pg_attrdef d ON d.adrelid = a.attrelid AND d.adnum = a.attnum
           WHERE n.nspname = %s AND c.relname = %s AND a.attnum > 0 AND NOT a.attisdropped
           ORDER BY a.attname""", [schema, table])
    columns = cursor.fetchall()
    # Foreign keys are compared by count only: Django names them itself, points
    # them at the swapped user table and emulates ON DELETE CASCADE in the ORM.
    cursor.execute(
        """SELECT con.conname, con.contype, pg_get_constraintdef(con.oid)
           FROM pg_constraint con
           JOIN pg_class c ON c.oid = con.conrelid
           JOIN pg_namespace n ON n.oid = c.relnamespace
           WHERE n.nspname = %s AND c.relname = %s AND con.contype <> 'f'
           ORDER BY con.conname""", [schema, table])
    constraints = cursor.fetchall()
    cursor.execute(
        """SELECT count(*) FROM pg_constraint con
           JOIN pg_class c ON c.oid = con.conrelid
           JOIN pg_namespace n ON n.oid = c.relnamespace
           WHERE n.nspname = %s AND c.relname = %s AND con.contype = 'f'
           """, [schema, table])
    foreign = cursor.fetchone()
    return columns, constraints, foreign


class ContractSqlDriftTests(TransactionTestCase):
    maxDiff = None

    def test_core_tables_match_migrations(self):
        with connection.cursor() as cursor:
            cursor.execute('DROP SCHEMA IF EXISTS %s CASCADE' % SCHEMA)
            cursor.execute('CREATE SCHEMA %s' % SCHEMA)
            try:
                cursor.execute('SET search_path TO %s' % SCHEMA)
                cursor.execute('CREATE TABLE maison_user (id bigint PRIMARY KEY)')
                for table in TABLES:
                    cursor.execute(_create_table_sql(table))
                cursor.execute('SET search_path TO public')
                for table in TABLES:
                    expected = _shape(cursor, 'public', table)
                    actual = _shape(cursor, SCHEMA, table)
                    self.assertEqual(actual[0], expected[0], '%s columns drifted' % table)
                    self.assertEqual(actual[1], expected[1], '%s constraints drifted' % table)
                    self.assertEqual(actual[2], expected[2], '%s foreign keys drifted' % table)
            finally:
                cursor.execute('SET search_path TO public')
                cursor.execute('DROP SCHEMA IF EXISTS %s CASCADE' % SCHEMA)
