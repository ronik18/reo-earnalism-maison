from django.conf import settings
from django.db import migrations, models

# Task 10 (carried from Task 6): a processed Paddle refund records Maison's earnings share from the approved
# adjustment's `payout_totals`, in the payment's payout currency, so the per-currency revenue record nets refunds.
# The share is set only on the processed row (and the 0004 guard freezes processed refunds); Razorpay refunds never
# carry one. When Paddle approves a refund without usable payout_totals (documented as nullable), the refund is still
# processed and the share is the payment's own payout earnings, flagged share_estimated (never above them) for review.
# search_path is pinned as in 0022.
SQL = r'''
CREATE FUNCTION maison_refund_payout_guard() RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog, public, pg_temp AS $$
DECLARE pay maison_payment%ROWTYPE;
BEGIN
  SELECT * INTO STRICT pay FROM maison_payment WHERE id=NEW.payment_id;
  IF NEW.status='processed' AND pay.provider='paddle' THEN
    IF NEW.payout_currency IS NULL OR NEW.payout_earnings_minor IS NULL OR NEW.payout_currency IS DISTINCT FROM pay.payout_currency THEN
      RAISE EXCEPTION 'processed Paddle refund needs its earnings share in the payment payout currency' USING ERRCODE='23514';
    END IF;
    IF NEW.share_estimated AND NEW.payout_earnings_minor>pay.payout_earnings_minor THEN
      RAISE EXCEPTION 'an estimated refund share never exceeds the payment payout earnings' USING ERRCODE='23514';
    END IF;
  ELSIF NEW.payout_currency IS NOT NULL OR NEW.payout_earnings_minor IS NOT NULL THEN
    RAISE EXCEPTION 'only a processed Paddle refund carries an earnings share' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER maison_refund_payout_guard BEFORE INSERT OR UPDATE ON maison_refund FOR EACH ROW EXECUTE FUNCTION maison_refund_payout_guard();
'''
REVERSE = '''
DROP TRIGGER maison_refund_payout_guard ON maison_refund;
DROP FUNCTION maison_refund_payout_guard();
'''


class Migration(migrations.Migration):

    dependencies = [
        ("billing", "0022_guard_search_path"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="refund",
            name="payout_currency",
            field=models.CharField(max_length=3, null=True),
        ),
        migrations.AddField(
            model_name="refund",
            name="payout_earnings_minor",
            field=models.PositiveBigIntegerField(null=True),
        ),
        migrations.AddField(
            model_name="refund",
            name="share_estimated",
            field=models.BooleanField(default=False),
        ),
        migrations.AddConstraint(
            model_name="refund",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(
                        ("payout_currency__isnull", True),
                        ("payout_earnings_minor__isnull", True),
                        ("share_estimated", False),
                    ),
                    models.Q(
                        ("payout_currency__regex", "^[A-Z]{3}$"),
                        ("payout_earnings_minor__isnull", False),
                    ),
                    _connector="OR",
                ),
                name="maison_refund_payout_pair",
            ),
        ),
        migrations.RunSQL(SQL, REVERSE),
    ]
