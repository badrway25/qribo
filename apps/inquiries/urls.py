from django.urls import path

from .views import (
    InquiryTransitionView,
    MyInquiriesView,
    ProviderInquiriesView,
    inquiry_create,
)

app_name = "inquiries"

urlpatterns = [
    path("listings/<slug:slug>/inquire/", inquiry_create, name="create"),
    path("me/inquiries/", MyInquiriesView.as_view(), name="my_inquiries"),
    path("dashboard/inquiries/", ProviderInquiriesView.as_view(), name="provider_inbox"),
    path("dashboard/inquiries/<int:pk>/transition/", InquiryTransitionView.as_view(), name="transition"),
]
