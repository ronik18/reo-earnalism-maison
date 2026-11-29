from django.db import migrations, models

# Task 6 fix round 1 (root ruling): a chargeback marks its subscription disputed. The mark is permanent: no update may
# clear or move it, so a later renewal can never be granted for a disputed agreement.
SQL = """
CREATE FUNCTION maison_subscription_dispute_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF OLD.disputed_at IS NOT NULL AND NEW.disputed_at IS DISTINCT FROM OLD.disputed_at THEN
    RAISE EXCEPTION 'A subscription dispute mark is permanent' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER maison_subscription_dispute_guard BEFORE UPDATE ON maison_subscription FOR EACH ROW
  EXECUTE FUNCTION maison_subscription_dispute_guard();
"""
REVERSE = 'DROP TRIGGER maison_subscription_dispute_guard ON maison_subscription; DROP FUNCTION maison_subscription_dispute_guard();'


class Migration(migrations.Migration):

    dependencies = [
        ("billing", "0020_requeue_paddle_adjustments"),
    ]

    operations = [
        migrations.AddField(
            model_name="subscription",
            name="disputed_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.RunSQL(SQL, REVERSE),
    ]
