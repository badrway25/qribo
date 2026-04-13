from django.views.generic import DetailView, ListView

from .models import Category, Event


class EventListView(ListView):
    model = Event
    template_name = "taxonomy/event_list.html"
    context_object_name = "events"

    def get_queryset(self):
        return (
            Event.objects.filter(is_active=True)
            .select_related("group")
            .order_by("group__order", "group__name_en", "order", "name_en")
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["groups"] = (
            Event.objects.filter(is_active=True, group__isnull=True)
            .prefetch_related("children")
            .order_by("order", "name_en")
        )
        return ctx


class EventDetailView(DetailView):
    model = Event
    template_name = "taxonomy/event_detail.html"
    context_object_name = "event"
    queryset = Event.objects.filter(is_active=True).select_related("group")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        event: Event = ctx["event"]
        ctx["children"] = (
            event.children.filter(is_active=True).order_by("order", "name_en")
            if event.is_group
            else Event.objects.none()
        )
        # Placeholder until M3 wires Listing ↔ Event.
        ctx["listings"] = []
        return ctx


class CategoryListView(ListView):
    model = Category
    template_name = "taxonomy/category_list.html"
    context_object_name = "categories"

    def get_queryset(self):
        return Category.objects.filter(is_active=True).select_related("parent")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["top_levels"] = (
            Category.objects.filter(is_active=True, parent__isnull=True)
            .prefetch_related("children")
            .order_by("order", "name_en")
        )
        return ctx


class CategoryDetailView(DetailView):
    model = Category
    template_name = "taxonomy/category_detail.html"
    context_object_name = "category"
    queryset = Category.objects.filter(is_active=True).select_related("parent")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        category: Category = ctx["category"]
        ctx["children"] = (
            category.children.filter(is_active=True).order_by("order", "name_en")
            if category.is_top_level
            else Category.objects.none()
        )
        ctx["listings"] = []
        return ctx
