import django.contrib.gis.db.models.fields
import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models
import django.contrib.postgres.indexes


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="PointOfInterest",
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
                ("name", models.CharField(max_length=200)),
                (
                    "category",
                    models.CharField(
                        choices=[
                            ("food", "Food & Drink"),
                            ("supermarket", "Supermarket"),
                            ("transport", "Public Transport"),
                            ("park", "Park & Green Space"),
                            ("shopping", "Shopping"),
                            ("school", "School & Education"),
                            ("nightlife", "Nightlife"),
                            ("health", "Health & Pharmacy"),
                        ],
                        db_index=True,
                        max_length=50,
                    ),
                ),
                ("address", models.CharField(blank=True, max_length=300)),
                ("description", models.TextField(blank=True)),
                (
                    "location",
                    django.contrib.gis.db.models.fields.PointField(srid=4326),
                ),
                (
                    "created_at",
                    models.DateTimeField(auto_now_add=True),
                ),
                (
                    "updated_at",
                    models.DateTimeField(auto_now=True),
                ),
            ],
            options={
                "verbose_name": "Point of Interest",
                "verbose_name_plural": "Points of Interest",
                "ordering": ["category", "name"],
            },
        ),
        migrations.AddIndex(
            model_name="pointofinterest",
            index=models.Index(fields=["category"], name="neighbourho_categor_idx"),
        ),
        # GiST index — required for efficient ST_DWithin / distance_lte spatial queries
        migrations.AddIndex(
            model_name="pointofinterest",
                index=django.contrib.postgres.indexes.GistIndex(
                fields=["location"], name="poi_location_gist"
            ),
        ),
    ]
