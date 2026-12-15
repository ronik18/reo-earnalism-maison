from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0010_preferences_play_mode"),
    ]

    operations = [
        migrations.AddIndex(
            model_name="ratelimitbucket",
            index=models.Index(fields=["expires_at"], name="maison_rate_bucket_expiry_idx"),
        ),
    ]
