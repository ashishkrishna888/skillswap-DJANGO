from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    bio = models.TextField(blank=True)
    time_credits = models.PositiveIntegerField(default=3)
    skills_offered = models.CharField(
        max_length=255,
        blank=True,
        help_text="Comma-separated skills",
    )
    skills_wanted = models.CharField(
        max_length=255,
        blank=True,
        help_text="Comma-separated skills",
    )
    profile_pic = models.ImageField(
        upload_to='profiles/',
        blank=True,
        null=True,
    )

    def __str__(self):
        return self.username

    @property
    def average_rating(self):
        avg = self.reviews_received.aggregate(models.Avg('rating'))['rating__avg']
        return round(avg, 1) if avg is not None else None

    @property
    def total_reviews_count(self):
        return self.reviews_received.count()
