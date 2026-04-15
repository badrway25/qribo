from django.urls import path

from . import views

app_name = "markets"

urlpatterns = [
    # M10 — universe hubs. Declared before the country patterns so the
    # ``univers`` prefix is never swallowed by the ``<slug:country>``
    # catch-all above it.
    path("univers/<slug:slug>/", views.universe_hub, name="universe"),
    path("<slug:country>/", views.country_home, name="country_home"),
    path("<slug:country>/<slug:slug>/", views.country_city, name="country_city"),
]
