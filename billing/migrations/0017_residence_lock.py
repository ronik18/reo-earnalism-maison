from django.db import migrations

# Spec 3.1 / preflight F14, F15: a declared billing residence cannot change country (or be removed from an active
# account) while the member has a paid order that is not fully refunded, an active or past-due subscription, or a
# refund still requested/approved/submitted/pending. Billing owns this guard because billing depends on accounts;
# accounts.residence maps the refusal (by trigger name) to residence_locked. Re-declaring the same country (a new
# notice version) stays allowed. Removal is allowed once the account is deactivated (privacy deletion).
LOCK = r"""
CREATE FUNCTION maison_residence_lock_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE member_id bigint; member_active boolean;
BEGIN
  IF TG_OP='UPDATE' AND NEW.user_id=OLD.user_id AND NEW.country=OLD.country THEN RETURN NEW; END IF;
  member_id:=OLD.user_id;
  IF TG_OP='DELETE' THEN
    SELECT is_active INTO member_active FROM auth_user WHERE id=member_id;
    IF NOT COALESCE(member_active,false) THEN RETURN OLD; END IF;
  END IF;
  IF EXISTS(SELECT 1 FROM maison_order WHERE user_id=member_id AND status='paid' AND fulfillment_status<>'refunded')
     OR EXISTS(SELECT 1 FROM maison_subscription WHERE user_id=member_id AND status IN ('active','past_due'))
     OR EXISTS(SELECT 1 FROM maison_refund r JOIN maison_payment p ON p.id=r.payment_id JOIN maison_order o ON o.id=p.order_id
               WHERE o.user_id=member_id AND r.status IN ('requested','approved','submitted','pending')) THEN
    RAISE EXCEPTION 'maison_residence_lock_guard: billing residence is locked while a paid order, an active or past-due subscription or a pending refund exists'
      USING ERRCODE='23514';
  END IF;
  IF TG_OP='DELETE' THEN RETURN OLD; END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER maison_residence_lock_guard BEFORE UPDATE OR DELETE ON maison_billing_residence FOR EACH ROW EXECUTE FUNCTION maison_residence_lock_guard();
"""
LOCK_REVERSE = 'DROP TRIGGER maison_residence_lock_guard ON maison_billing_residence; DROP FUNCTION maison_residence_lock_guard();'


class Migration(migrations.Migration):
    dependencies = [('billing', '0016_markets_and_paddle'), ('accounts', '0008_billing_residence')]
    operations = [migrations.RunSQL(LOCK, LOCK_REVERSE)]
