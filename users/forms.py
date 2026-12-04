from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import CustomUser


class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        help_text="Required. A valid email address for swap notifications."
    )
    skills_offered = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. Python Programming, Graphic Design, Gardening, Piano'
        }),
        help_text="Comma-separated skills you can teach or share with others."
    )
    skills_wanted = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. Spanish Conversation, Web Design, Cooking, Photography'
        }),
        help_text="Comma-separated skills you want to learn or receive help with."
    )
    bio = forms.CharField(
        max_length=1000,
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 3,
            'placeholder': 'Tell the SkillSwap community about yourself...'
        }),
        help_text="Brief introduction about your background and interests."
    )

    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = (
            'username',
            'email',
            'skills_offered',
            'skills_wanted',
            'bio',
        )


class CustomUserProfileUpdateForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(required=True)
    skills_offered = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. Python, Cooking, Guitar'
        }),
        help_text="Comma-separated skills you can offer."
    )
    skills_wanted = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. Spanish, Carpentry, Public Speaking'
        }),
        help_text="Comma-separated skills you want to learn."
    )
    bio = forms.CharField(
        max_length=1000,
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 4,
            'placeholder': 'Tell others what you are passionate about!'
        })
    )

    class Meta:
        model = CustomUser
        fields = (
            'first_name',
            'last_name',
            'email',
            'bio',
            'skills_offered',
            'skills_wanted',
            'profile_pic',
        )
