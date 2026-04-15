from django.urls import path

from . import views

app_name = "approvals"

urlpatterns = [
    path("", views.queue, name="queue"),
    path("<slug:slug>/", views.detail, name="detail"),
    path("<slug:slug>/transition/", views.transition, name="transition"),
]
