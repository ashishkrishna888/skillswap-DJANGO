from django.contrib import admin
from .models import ServiceListing


@admin.register(ServiceListing)
class ServiceListingAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'user',
        'listing_type',
        'category',
        'estimated_hours',
        'is_active',
        'created_at',
    )
    list_filter = ('listing_type', 'category', 'is_active', 'created_at')
    search_fields = ('title', 'description', 'user__username', 'user__email')
