from django.urls import path

from .views import (
    ProviderDashboardView,
    ProviderOnboardingView,
    ProviderPublicDetailView,
)

app_name = "providers"

# Mounted at project root; the two roots (`/dashboard/` and `/providers/`)
# live together so they share the `providers:` namespace cleanly.
urlpatterns = [
    path("dashboard/", ProviderDashboardView.as_view(), name="dashboard"),
    path("dashboard/onboarding/", ProviderOnboardingView.as_view(), name="onboarding"),
    path("providers/<slug:slug>/", ProviderPublicDetailView.as_view(), name="public_detail"),
]
