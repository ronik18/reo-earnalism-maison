# Xendit (SG/PH/TH, processor; sandbox only until the owner approves): the same market table, order provider list and
# verifier sources as billing.markets.MARKETS / billing.models, and the paid-entitlement guard learns the Xendit
# verification sources (test source only for test_only orders, live source only for live orders).

from django.conf import settings
from django.db import migrations, models



def _guard_sql():
    from importlib import import_module
    source = import_module('billing.migrations.0016_markets_and_paddle').ENTITLEMENT_GUARD
    source = source.replace('CREATE FUNCTION', 'CREATE OR REPLACE FUNCTION', 1)
    source = source[:source.index('CREATE TRIGGER')]  # the trigger itself stays as 0016 created it
    source = source.replace("'razorpay_api_test','paddle_api_sandbox','synthetic_test'", "'razorpay_api_test','paddle_api_sandbox','xendit_api_test','synthetic_test'")
    source = source.replace("'razorpay_api_live','paddle_api_live'", "'razorpay_api_live','paddle_api_live','xendit_api_live'")
    source = source.replace('LANGUAGE plpgsql AS', 'LANGUAGE plpgsql SET search_path = pg_catalog, public, pg_temp AS')
    return source


class Migration(migrations.Migration):

    dependencies = [
        ("billing", "0023_refund_payout_earnings"),
        ("learning", "0006_track_sponsor"),
        ("library", "0012_merge_0009_timingmap_chapters_0011_guard_search_path"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="offer",
            name="maison_offer_market_provider",
        ),
        migrations.RemoveConstraint(
            model_name="order",
            name="maison_order_provider",
        ),
        migrations.RemoveConstraint(
            model_name="order",
            name="maison_order_market_currency",
        ),
        migrations.RemoveConstraint(
            model_name="payment",
            name="maison_payment_verification_source",
        ),
        migrations.AddConstraint(
            model_name="offer",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(
                        ("currency", "INR"), ("market", "IN"), ("provider", "razorpay")
                    ),
                    models.Q(
                        ("currency", "USD"), ("market", "US"), ("provider", "paddle")
                    ),
                    models.Q(
                        ("currency", "GBP"), ("market", "GB"), ("provider", "paddle")
                    ),
                    models.Q(
                        ("currency", "SGD"), ("market", "SG"), ("provider", "xendit")
                    ),
                    models.Q(
                        ("currency", "PHP"), ("market", "PH"), ("provider", "xendit")
                    ),
                    models.Q(
                        ("currency", "THB"), ("market", "TH"), ("provider", "xendit")
                    ),
                    _connector="OR",
                ),
                name="maison_offer_market_provider",
            ),
        ),
        migrations.AddConstraint(
            model_name="order",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("provider__in", ["unconfigured", "razorpay", "paddle", "xendit"])
                ),
                name="maison_order_provider",
            ),
        ),
        migrations.AddConstraint(
            model_name="order",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("provider", "unconfigured"),
                    models.Q(
                        ("currency", "INR"), ("market", "IN"), ("provider", "razorpay")
                    ),
                    models.Q(
                        ("currency", "USD"), ("market", "US"), ("provider", "paddle")
                    ),
                    models.Q(
                        ("currency", "GBP"), ("market", "GB"), ("provider", "paddle")
                    ),
                    models.Q(
                        ("currency", "SGD"), ("market", "SG"), ("provider", "xendit")
                    ),
                    models.Q(
                        ("currency", "PHP"), ("market", "PH"), ("provider", "xendit")
                    ),
                    models.Q(
                        ("currency", "THB"), ("market", "TH"), ("provider", "xendit")
                    ),
                    _connector="OR",
                ),
                name="maison_order_market_currency",
            ),
        ),
        migrations.AddConstraint(
            model_name="payment",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("verification_source", "synthetic_test"),
                    models.Q(
                        ("provider", "razorpay"),
                        (
                            "verification_source__in",
                            ["razorpay_api_test", "razorpay_api_live"],
                        ),
                    ),
                    models.Q(
                        ("provider", "paddle"),
                        (
                            "verification_source__in",
                            ["paddle_api_sandbox", "paddle_api_live"],
                        ),
                    ),
                    models.Q(
                        ("provider", "xendit"),
                        (
                            "verification_source__in",
                            ["xendit_api_test", "xendit_api_live"],
                        ),
                    ),
                    _connector="OR",
                ),
                name="maison_payment_verification_source",
            ),
        ),
        migrations.RunSQL(_guard_sql(), migrations.RunSQL.noop),
    ]
