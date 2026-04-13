from django.urls import path

from .views import (
    ListingReviewCreateView,
    MyReviewsView,
    ProviderReviewCreateView,
    ProviderReviewsView,
)

app_name = "reviews"

urlpatterns = [
    path("me/reviews/", MyReviewsView.as_view(), name="my_reviews"),
    path("dashboard/reviews/", ProviderReviewsView.as_view(), name="provider_inbox"),
    path("providers/<slug:slug>/review/", ProviderReviewCreateView.as_view(), name="create_for_provider"),
    path("listings/<slug:slug>/review/", ListingReviewCreateView.as_view(), name="create_for_listing"),
]
