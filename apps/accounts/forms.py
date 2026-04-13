from django import forms
from django.contrib.auth.forms import (
    UserChangeForm as BaseUserChangeForm,
)
from django.contrib.auth.forms import (
    UserCreationForm as BaseUserCreationForm,
)

from .models import User, UserProfile


class UserCreationForm(BaseUserCreationForm):
    """Admin form for creating a new user (email-only)."""

    class Meta(BaseUserCreationForm.Meta):
        model = User
        fields = ("email",)


class UserChangeForm(BaseUserChangeForm):
    """Admin form for editing an existing user."""

    class Meta(BaseUserChangeForm.Meta):
        model = User


class ProfileForm(forms.ModelForm):
    """Public-facing form used on /me/profile/."""

    class Meta:
        model = UserProfile
        fields = ("display_name", "avatar", "preferred_language")
