from django import forms
from .models import SwapRequest, Review


class SwapRequestForm(forms.ModelForm):
    hours = forms.IntegerField(
        min_value=1,
        max_value=24,
        initial=1,
        label="Hours Requested (Time Credits)",
        help_text="1 hour = 1 Time Credit. Must not exceed your available balance."
    )
    message = forms.CharField(
        widget=forms.Textarea(attrs={
            'rows': 4,
            'placeholder': 'Introduce yourself, what you need or offer, and proposed availability...'
        }),
        help_text="Provide clear details and preferred dates/times."
    )

    class Meta:
        model = SwapRequest
        fields = ['hours', 'message']

    def __init__(self, *args, requester=None, listing=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.requester = requester
        self.listing = listing

    def clean_hours(self):
        hours = self.cleaned_data.get('hours')
        if self.requester and self.requester.time_credits < hours:
            raise forms.ValidationError(
                f"You only have {self.requester.time_credits} Time Credits available, but {hours} are required for this swap."
            )
        return hours


class ReviewForm(forms.ModelForm):
    rating = forms.ChoiceField(
        choices=Review.RATING_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="Rating",
        help_text="Rate your exchange experience from 1 (Poor) to 5 (Excellent)."
    )
    comment = forms.CharField(
        widget=forms.Textarea(attrs={
            'rows': 4,
            'placeholder': 'Share details about the swap experience, punctuality, and knowledge gained...'
        }),
        label="Feedback / Review Comment",
        help_text="Honest reviews help keep the SkillSwap community trustworthy."
    )

    class Meta:
        model = Review
        fields = ['rating', 'comment']
