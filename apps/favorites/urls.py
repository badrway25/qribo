from django.urls import path

from .views import MyFavoritesView, favorite_toggle

app_name = "favorites"

urlpatterns = [
    path("me/favorites/", MyFavoritesView.as_view(), name="my_favorites"),
    path("me/favorites/toggle/<slug:slug>/", favorite_toggle, name="toggle"),
]
