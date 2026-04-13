from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.views.generic import TemplateView, UpdateView

from .forms import ProfileForm
from .models import UserProfile


class DashboardView(LoginRequiredMixin, TemplateView):
    """Customer dashboard shell. Individual cards will land in later milestones."""

    template_name = "accounts/dashboard.html"


class ProfileEditView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    """Edit the current user's profile."""

    model = UserProfile
    form_class = ProfileForm
    template_name = "accounts/profile_edit.html"
    success_url = reverse_lazy("accounts:dashboard")
    success_message = "Your profile has been updated."

    def get_object(self, queryset=None) -> UserProfile:
        # Relies on the post_save signal that ensures every User has a profile.
        return self.request.user.profile
