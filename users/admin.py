from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = (
        'username',
        'email',
        'time_credits',
        'skills_offered',
        'skills_wanted',
        'display_rating',
        'is_staff',
        'is_active',
    )
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'groups')
    search_fields = ('username', 'email', 'skills_offered', 'skills_wanted')
    ordering = ('username',)

    fieldsets = UserAdmin.fieldsets + (
        (
            'SkillSwap Profile',
            {
                'fields': (
                    'bio',
                    'time_credits',
                    'skills_offered',
                    'skills_wanted',
                    'profile_pic',
                )
            },
        ),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            'SkillSwap Profile',
            {
                'fields': (
                    'bio',
                    'time_credits',
                    'skills_offered',
                    'skills_wanted',
                    'profile_pic',
                )
            },
        ),
    )

    @admin.display(description="Rating")
    def display_rating(self, obj):
        avg = obj.average_rating
        return f"⭐ {avg}/5" if avg else "No reviews"
