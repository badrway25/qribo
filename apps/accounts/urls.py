from django.urls import path

from .views import DashboardView, ProfileEditView

app_name = "accounts"

urlpatterns = [
    path("", DashboardView.as_view(), name="dashboard"),
    path("profile/", ProfileEditView.as_view(), name="profile_edit"),
]
