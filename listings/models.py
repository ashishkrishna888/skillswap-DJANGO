from django.conf import settings
from django.db import models
from django.urls import reverse


class ServiceListing(models.Model):
    TYPE_OFFER = 'OFFER'
    TYPE_REQUEST = 'REQUEST'
    TYPE_CHOICES = [
        (TYPE_OFFER, 'Offer (I can teach/help)'),
        (TYPE_REQUEST, 'Request (I want to learn/need help)'),
    ]

    CATEGORY_CHOICES = [
        ('Tech & Coding', 'Tech & Coding'),
        ('Music & Arts', 'Music & Arts'),
        ('Academics', 'Academics'),
        ('Career & Resume', 'Career & Resume'),
        ('Fitness', 'Fitness'),
        ('Other', 'Other'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='listings'
    )
    title = models.CharField(max_length=150)
    description = models.TextField()
    listing_type = models.CharField(
        max_length=10,
        choices=TYPE_CHOICES,
        default=TYPE_OFFER
    )
    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES,
        default='Tech & Coding'
    )
    estimated_hours = models.PositiveIntegerField(
        default=1,
        help_text="Estimated time in hours for this exchange (1 hr = 1 credit)."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.listing_type}] {self.title} by {self.user.username}"

    def get_absolute_url(self):
        return reverse('listings:detail', kwargs={'pk': self.pk})
