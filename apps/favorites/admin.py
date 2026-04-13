from django.contrib import admin

from .models import Favorite


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ("user", "listing", "created_at")
    list_filter = ("created_at",)
    search_fields = ("user__email", "listing__title_en", "listing__slug")
    autocomplete_fields = ("user", "listing")
    list_select_related = ("user", "listing")
    date_hierarchy = "created_at"
    list_per_page = 50
