from django.contrib.auth.models import User
from django.contrib.gis.db import models
from django.contrib.postgres.indexes import GistIndex


class PointOfInterest(models.Model):
    CATEGORY_CHOICES = [
        ('food', 'Food & Drink'),
        ('supermarket', 'Supermarket'),
        ('transport', 'Public Transport'),
        ('park', 'Park & Green Space'),
        ('shopping', 'Shopping'),
        ('school', 'School & Education'),
        ('nightlife', 'Nightlife'),
        ('health', 'Health & Pharmacy'),
    ]

    name = models.CharField(max_length=200)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, db_index=True)
    address = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True)
    location = models.PointField(srid=4326)
    is_user_submitted = models.BooleanField(default=False)
    submitted_by = models.ForeignKey(
        User, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name='submitted_pois',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Point of Interest"
        verbose_name_plural = "Points of Interest"
        ordering = ['category', 'name']
        indexes = [
            models.Index(fields=['category'], name='poi_category_idx'),
            GistIndex(fields=['location'], name='poi_location_gist'),
        ]

    def __str__(self):
        return f"{self.name} ({self.get_category_display()})"

    @property
    def latitude(self):
        return self.location.y

    @property
    def longitude(self):
        return self.location.x


class MobileToken(models.Model):
    """Persistent auth token for the Cordova mobile app (cookie-independent)."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mobile_tokens')
    token = models.CharField(max_length=64, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} — {self.token[:8]}…"


class SavedPlace(models.Model):
    """Bookmark linking a user (or anonymous session) to a POI."""
    user = models.ForeignKey(
        User, null=True, blank=True,
        on_delete=models.CASCADE,
        related_name='saved_places',
    )
    session_key = models.CharField(max_length=40, db_index=True, blank=True, default='')
    poi = models.ForeignKey(
        PointOfInterest,
        on_delete=models.CASCADE,
        related_name='saved_by',
    )
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Saved Place"
        verbose_name_plural = "Saved Places"
        ordering = ['-saved_at']

    def __str__(self):
        owner = self.user.username if self.user_id else f"session {self.session_key[:8]}…"
        return f"{owner} → {self.poi.name}"
