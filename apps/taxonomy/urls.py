from django.urls import path

from .views import CategoryDetailView, CategoryListView, EventDetailView, EventListView

app_name = "taxonomy"

urlpatterns = [
    path("events/", EventListView.as_view(), name="event_list"),
    path("events/<slug:slug>/", EventDetailView.as_view(), name="event_detail"),
    path("categories/", CategoryListView.as_view(), name="category_list"),
    path("categories/<slug:slug>/", CategoryDetailView.as_view(), name="category_detail"),
]
