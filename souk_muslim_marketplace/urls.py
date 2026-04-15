"""Root URL configuration.

Domain URLconfs are mounted here as apps are wired up. Allauth supplies the
auth routes under ``/accounts/``; the customer dashboard lives under ``/me/``.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.common.views import HomeView

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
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
