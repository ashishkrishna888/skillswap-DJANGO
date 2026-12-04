from django import forms
from .models import ServiceListing


class ServiceListingForm(forms.ModelForm):
    title = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g., Python & Django Tutoring for Beginners'
        }),
        help_text="A clear, descriptive title for what you are offering or requesting."
    )
    description = forms.CharField(
        widget=forms.Textarea(attrs={
            'rows': 5,
            'placeholder': 'Explain what is covered, expectations, scheduling flexibility, and prerequisites...'
        }),
        help_text="Detailed description of your service or request."
    )
    estimated_hours = forms.IntegerField(
        min_value=1,
        max_value=24,
        initial=1,
        help_text="Estimated exchange duration (1 hour = 1 Time Credit)."
    )

    class Meta:
        model = ServiceListing
        fields = [
            'title',
            'listing_type',
            'category',
            'estimated_hours',
            'description',
            'is_active',
        ]
