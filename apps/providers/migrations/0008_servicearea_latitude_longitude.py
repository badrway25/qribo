"""M15 — add city-centroid coords to ServiceArea.

Nullable `latitude` + `longitude`. Used exclusively by the new
``apps.geo.distance`` helpers to compute *approximate* nearby-distance
labels and to apply an optional radius filter on search. No per-listing
coords — city-centroid is the only precision tier we claim.

Backfill is idempotent and ships with ``seed_cities``: running
``python manage.py seed_cities`` after the migration upserts coords for
every supported country. Unseeded rows keep ``(None, None)``, which the
distance helpers interpret as "no proximity signal available".
"""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('providers', '0007_providerprofile_storefront_cover'),
    ]

    operations = [
        migrations.AddField(
            model_name='servicearea',
            name='latitude',
            field=models.DecimalField(
                blank=True,
                decimal_places=6,
                help_text='City-centroid latitude. Used for approximate distance signals only — we never claim per-listing precision.',
                max_digits=9,
                null=True,
                verbose_name='latitude',
            ),
        ),
        migrations.AddField(
            model_name='servicearea',
            name='longitude',
            field=models.DecimalField(
                blank=True,
                decimal_places=6,
                help_text='City-centroid longitude. Used for approximate distance signals only — we never claim per-listing precision.',
                max_digits=9,
                null=True,
                verbose_name='longitude',
            ),
        ),
    ]
