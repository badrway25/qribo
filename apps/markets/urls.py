from django.urls import path

from . import views

app_name = "markets"

urlpatterns = [
    path("<slug:country>/", views.country_home, name="country_home"),
    path("<slug:country>/<slug:slug>/", views.country_city, name="country_city"),
]
