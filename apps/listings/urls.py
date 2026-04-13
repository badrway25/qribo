from django.urls import path

from .views import (
    DashboardListingCreateView,
    DashboardListingListView,
    DashboardListingTransitionView,
    DashboardListingUpdateView,
    PublicListingDetailView,
)

app_name = "listings"

# Mounted at project root. Shares URL space with providers' /dashboard/ — the
# provider dashboard itself owns /dashboard/, while listing surfaces live
# under /dashboard/listings/.
urlpatterns = [
    path("dashboard/listings/", DashboardListingListView.as_view(), name="dashboard_list"),
    path("dashboard/listings/new/", DashboardListingCreateView.as_view(), name="dashboard_create"),
    path("dashboard/listings/<slug:slug>/edit/", DashboardListingUpdateView.as_view(), name="dashboard_edit"),
    path("dashboard/listings/<slug:slug>/transition/", DashboardListingTransitionView.as_view(), name="dashboard_transition"),
    path("listings/<slug:slug>/", PublicListingDetailView.as_view(), name="public_detail"),
]
