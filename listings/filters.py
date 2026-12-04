import django_filters
from django import forms
from django.db.models import Q
from .models import ServiceListing


class ServiceListingFilter(django_filters.FilterSet):
    q = django_filters.CharFilter(
        method='filter_keyword',
        label='Search Keywords',
        widget=forms.TextInput(attrs={
            'placeholder': 'Search title or description...',
            'class': 'form-control',
        })
    )
    category = django_filters.ChoiceFilter(
        choices=ServiceListing.CATEGORY_CHOICES,
        empty_label='All Categories',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    listing_type = django_filters.ChoiceFilter(
        choices=ServiceListing.TYPE_CHOICES,
        empty_label='All Types (Offer & Request)',
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = ServiceListing
        fields = ['q', 'category', 'listing_type']

    def filter_keyword(self, queryset, name, value):
        if value:
            return queryset.filter(
                Q(title__icontains=value) | Q(description__icontains=value)
            )
        return queryset
