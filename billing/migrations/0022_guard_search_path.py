from django.db import migrations

# Task A5 fix round 1 (root ruling): pin search_path on this app's PL/pgSQL guard and trigger functions so a
# session's temporary table can never shadow the unqualified tables they read. pg_temp is listed last on purpose:
# when it is omitted, PostgreSQL searches the temporary schema first for relations.
FUNCTIONS = ['maison_refund_guard', 'maison_payment_identity_guard', 'maison_order_snapshot_guard', 'maison_invoice_immutable_guard', 'maison_subscription_guard', 'maison_mandate_guard', 'maison_subscription_plan_guard', 'maison_subscription_offer_guard', 'maison_invoice_artifact_guard', 'maison_payment_allocation_guard', 'maison_financial_document_guard', 'maison_verified_mandate_guard', 'maison_paid_entitlement_guard', 'maison_residence_lock_guard', 'maison_subscription_dispute_guard']
SQL = ''.join(f'ALTER FUNCTION public.{name}() SET search_path = pg_catalog, public, pg_temp;' for name in FUNCTIONS)
REVERSE = ''.join(f'ALTER FUNCTION public.{name}() RESET search_path;' for name in FUNCTIONS)


class Migration(migrations.Migration):

    dependencies = [
        ("billing", "0021_subscription_disputed"),
    ]

    operations = [migrations.RunSQL(SQL, REVERSE)]
