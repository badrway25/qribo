from django.urls import path

from .views import (
    OnboardingEntryView,
    ProviderDashboardView,
    ProviderPublicDetailView,
    StepBusinessView,
    StepContactView,
    StepFocusView,
    StepListingView,
    StepReviewView,
)

app_name = "providers"

# Mounted at project root; the two roots (`/dashboard/` and `/providers/`)
# live together so they share the `providers:` namespace cleanly.
urlpatterns = [
    path("dashboard/", ProviderDashboardView.as_view(), name="dashboard"),
    # Onboarding wizard — entry point routes to the right step based on progress.
    path("dashboard/onboarding/", OnboardingEntryView.as_view(), name="onboarding"),
    path(
        "dashboard/onboarding/business/",
        StepBusinessView.as_view(),
        name="onboarding_business",
    ),
    path(
        "dashboard/onboarding/focus/",
        StepFocusView.as_view(),
        name="onboarding_focus",
    ),
    path(
        "dashboard/onboarding/contact/",
        StepContactView.as_view(),
        name="onboarding_contact",
    ),
    path(
        "dashboard/onboarding/listing/",
        StepListingView.as_view(),
        name="onboarding_listing",
    ),
    path(
        "dashboard/onboarding/review/",
        StepReviewView.as_view(),
        name="onboarding_review",
    ),
    path("providers/<slug:slug>/", ProviderPublicDetailView.as_view(), name="public_detail"),
]
