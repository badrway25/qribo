from django.urls import path

from .views import (
    InquiryTransitionView,
    MyInquiriesView,
    MyQuoteRequestsView,
    ProviderInquiriesView,
    ProviderQuoteInboxView,
    QuoteRequestRespondView,
    QuoteRequestTransitionView,
    inquiry_create,
    quote_request_create,
)

app_name = "inquiries"

urlpatterns = [
    # Inquiries (M5)
    path("listings/<slug:slug>/inquire/", inquiry_create, name="create"),
    path("me/inquiries/", MyInquiriesView.as_view(), name="my_inquiries"),
    path("dashboard/inquiries/", ProviderInquiriesView.as_view(), name="provider_inbox"),
    path("dashboard/inquiries/<int:pk>/transition/", InquiryTransitionView.as_view(), name="transition"),
    # Quote requests (M7.5)
    path("listings/<slug:slug>/quote/", quote_request_create, name="quote_create"),
    path("me/quote-requests/", MyQuoteRequestsView.as_view(), name="my_quote_requests"),
    path("dashboard/quote-requests/", ProviderQuoteInboxView.as_view(), name="provider_quote_inbox"),
    path("dashboard/quote-requests/<int:pk>/respond/", QuoteRequestRespondView.as_view(), name="quote_respond"),
    path("dashboard/quote-requests/<int:pk>/transition/", QuoteRequestTransitionView.as_view(), name="quote_transition"),
]
