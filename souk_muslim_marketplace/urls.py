"""Root URL configuration.

Domain URLconfs are mounted here as apps are wired up. Allauth supplies the
auth routes under ``/accounts/``; the customer dashboard lives under ``/me/``.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.templatetags.static import static as static_url
from django.urls import include, path
from django.views.generic.base import RedirectView

from apps.common.views import (
    HomeView,
    LabV2HomeView,
    cities_api,
    forget_city_view,
    request_city_view,
    snap_city_view,
)

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("lab/v2/", LabV2HomeView.as_view(), name="lab_v2_home"),
    # 302 so prod ManifestStaticFilesStorage hash changes aren't frozen by browser cache.
    path(
        "favicon.ico",
        RedirectView.as_view(url=static_url("img/favicon/favicon.ico"), permanent=False),
    ),
    # M12 — city autocomplete JSON API for the onboarding picker.
    path("api/cities/", cities_api, name="cities_api"),
    # M11 — clears the city-memory cookie. POST-only (CSRF-protected),
    # redirects to ?next or the referer so it works from any page.
    path("near-you/forget/", forget_city_view, name="forget_city"),
    # M11.6 — browser geolocation: POST {lat, lng} → snap to nearest
    # seeded BE city and stamp souk_city.
    path("near-you/snap/", snap_city_view, name="snap_city"),
    # M11.9 — lightweight "seed my city" signal.
    path("near-you/request-city/", request_city_view, name="request_city"),
    path("admin/approvals/", include("apps.approvals.urls", namespace="approvals")),
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),  # exposes set_language POST
    path("accounts/", include("allauth.urls")),
    path("me/", include("apps.accounts.urls", namespace="accounts")),
    path("", include("apps.taxonomy.urls", namespace="taxonomy")),
    path("", include("apps.providers.urls", namespace="providers")),
    path("", include("apps.listings.urls", namespace="listings")),
    path("", include("apps.favorites.urls", namespace="favorites")),
    path("", include("apps.inquiries.urls", namespace="inquiries")),
    path("", include("apps.reviews.urls", namespace="reviews")),
    path("", include("apps.search.urls", namespace="search")),
    path("", include("apps.markets.urls", namespace="markets")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
