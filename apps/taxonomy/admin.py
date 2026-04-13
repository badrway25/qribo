from django.contrib import admin
from django.utils.html import format_html

from .models import Category, Event


class _TaxonomyNodeAdmin(admin.ModelAdmin):
    """Shared admin behaviour for Event and Category."""

    prepopulated_fields = {"slug": ("name_en",)}
    list_editable = ("is_active", "order")
    search_fields = ("name_en", "name_fr", "name_it", "name_ar", "name_es", "slug")
    list_per_page = 50
    save_on_top = True
    fieldsets = (
        (None, {"fields": ("slug", "is_active", "order")}),
        ("Name", {"fields": ("name_fr", "name_it", "name_ar", "name_en", "name_es")}),
        ("Description", {"fields": ("description_fr", "description_it", "description_ar", "description_en", "description_es")}),
    )


@admin.register(Event)
class EventAdmin(_TaxonomyNodeAdmin):
    list_display = ("tree_label", "slug", "group", "is_active", "order")
    list_filter = ("is_active", "group")
    autocomplete_fields = ("group",)
    list_select_related = ("group",)
    ordering = ("group__order", "group__name_en", "order", "name_en")

    fieldsets = (
        (None, {"fields": ("group", "slug", "is_active", "order")}),
        ("Name", {"fields": ("name_fr", "name_it", "name_ar", "name_en", "name_es")}),
        ("Description", {"fields": ("description_fr", "description_it", "description_ar", "description_en", "description_es")}),
    )

    @admin.display(description="Event", ordering="name_en")
    def tree_label(self, obj: Event) -> str:
        if obj.group_id is None:
            return format_html("<strong>{}</strong>", obj.name_en)
        return format_html("— {}", obj.name_en)


@admin.register(Category)
class CategoryAdmin(_TaxonomyNodeAdmin):
    list_display = ("tree_label", "slug", "parent", "applies_to", "is_active", "order")
    list_filter = ("is_active", "applies_to", "parent")
    autocomplete_fields = ("parent",)
    list_select_related = ("parent",)
    ordering = ("parent__order", "parent__name_en", "order", "name_en")

    fieldsets = (
        (None, {"fields": ("parent", "slug", "applies_to", "is_active", "order")}),
        ("Name", {"fields": ("name_fr", "name_it", "name_ar", "name_en", "name_es")}),
        ("Description", {"fields": ("description_fr", "description_it", "description_ar", "description_en", "description_es")}),
    )

    @admin.display(description="Category", ordering="name_en")
    def tree_label(self, obj: Category) -> str:
        if obj.parent_id is None:
            return format_html("<strong>{}</strong>", obj.name_en)
        return format_html("— {}", obj.name_en)
