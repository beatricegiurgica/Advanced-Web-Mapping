import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("neighbourhoods", "0001_initial"),
    ]

    operations = [
        # Add is_user_submitted flag to PointOfInterest
        migrations.AddField(
            model_name="pointofinterest",
            name="is_user_submitted",
            field=models.BooleanField(default=False),
        ),
        # Create SavedPlace model
        migrations.CreateModel(
            name="SavedPlace",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "session_key",
                    models.CharField(db_index=True, max_length=40),
                ),
                (
                    "poi",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="saved_by",
                        to="neighbourhoods.pointofinterest",
                    ),
                ),
                (
                    "saved_at",
                    models.DateTimeField(auto_now_add=True),
                ),
            ],
            options={
                "verbose_name": "Saved Place",
                "verbose_name_plural": "Saved Places",
                "ordering": ["-saved_at"],
            },
        ),
        migrations.AlterUniqueTogether(
            name="savedplace",
            unique_together={("session_key", "poi")},
        ),
    ]
