from django.db.models import Count, Q
from django.views.generic import DetailView, ListView

from apps.listings.models import Listing

from .models import Category, Event


def _published_listings():
    """Base queryset: published listings whose provider is approved.

    Centralised here so every taxonomy/provider surface applies the same
    visibility rule. Kept local (not on a Listing manager) to avoid
    coupling listing ORM internals to taxonomy views.
    """
    return (
        Listing.objects.filter(
            state=Listing.State.PUBLISHED,
            provider__verification_state="approved",
        )
        .select_related("provider")
        .prefetch_related("images")
    )


def _listing_count_map(model):
    """Return {node_id: published_listing_count} for a taxonomy model.

    Used to decorate tiles with a real "N annonces" pill. A dict lookup
    is cheaper than N per-node queries when the index shows 10+ tiles.
    """
    counts = (
        model.objects.filter(is_active=True)
        .annotate(
            n=Count(
                "listings",
                filter=Q(
                    listings__state=Listing.State.PUBLISHED,
                    listings__provider__verification_state="approved",
                ),
                distinct=True,
            )
        )
        .values_list("pk", "n")
    )
    return dict(counts)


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
        ctx["listing_counts"] = _listing_count_map(Event)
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
        ctx["listings"] = (
            _published_listings().filter(events=event).distinct().order_by("-updated_at")
        )

        # Cross-axis bridge: categories that co-occur on published listings
        # attached to this event. When the DB is seed-only (no listings),
        # fall back to the top-level categories so the block never renders
        # empty.
        related_categories = (
            Category.objects.filter(
                is_active=True,
                listings__state=Listing.State.PUBLISHED,
                listings__provider__verification_state="approved",
                listings__events=event,
            )
            .annotate(n=Count("listings", distinct=True))
            .order_by("-n", "order", "name_en")
            .distinct()[:4]
        )
        if not related_categories:
            related_categories = Category.objects.filter(
                is_active=True, parent__isnull=True
            ).order_by("order", "name_en")[:4]
        ctx["related_categories"] = related_categories

        # Sibling events under the same group — used for the "Meanwhile,
        # browse" block when listings are empty.
        if event.group_id:
            ctx["siblings"] = (
                Event.objects.filter(is_active=True, group_id=event.group_id)
                .exclude(pk=event.pk)
                .order_by("order", "name_en")[:6]
            )
        else:
            ctx["siblings"] = Event.objects.none()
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
        ctx["listing_counts"] = _listing_count_map(Category)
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
        ctx["listings"] = (
            _published_listings()
            .filter(categories=category)
            .distinct()
            .order_by("-updated_at")
        )

        # Cross-axis bridge: events that co-occur on published listings in
        # this category. Same fallback rule as CategoryDetailView — show
        # top-level event hubs when the DB has no real signal yet.
        related_events = (
            Event.objects.filter(
                is_active=True,
                listings__state=Listing.State.PUBLISHED,
                listings__provider__verification_state="approved",
                listings__categories=category,
            )
            .annotate(n=Count("listings", distinct=True))
            .order_by("-n", "order", "name_en")
            .distinct()[:4]
        )
        if not related_events:
            related_events = Event.objects.filter(
                is_active=True, group__isnull=True
            ).order_by("order", "name_en")[:4]
        ctx["related_events"] = related_events

        # Sibling sub-categories under the same parent — feeds the
        # "Meanwhile, browse" block when this category has no listings.
        if category.parent_id:
            ctx["siblings"] = (
                Category.objects.filter(is_active=True, parent_id=category.parent_id)
                .exclude(pk=category.pk)
                .order_by("order", "name_en")[:6]
            )
        else:
            ctx["siblings"] = Category.objects.none()
        return ctx
