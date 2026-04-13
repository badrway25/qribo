from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST
from django.views.generic import ListView

from apps.listings.models import Listing

from .models import Favorite


@require_POST
@login_required
def favorite_toggle(request, slug: str):
    """POST-only toggle. Idempotent — a double-click cleanly returns to the
    'not favorited' state without raising on the unique constraint."""
    listing = get_object_or_404(Listing, slug=slug)
    fav, created = Favorite.objects.get_or_create(user=request.user, listing=listing)
    if created:
        messages.success(request, _("Added to your favorites."))
    else:
        fav.delete()
        messages.info(request, _("Removed from your favorites."))
    next_url = request.POST.get("next") or listing.get_absolute_url()
    return HttpResponseRedirect(next_url)


class MyFavoritesView(LoginRequiredMixin, ListView):
    template_name = "favorites/my_favorites.html"
    context_object_name = "listings"
    paginate_by = None

    def get_queryset(self):
        # Only surface favorites whose listing is still publicly visible.
        # Historical Favorite rows for hidden/archived/de-approved listings
        # remain in the DB but are filtered here at read time.
        favorites = (
            Favorite.objects.filter(user=self.request.user)
            .select_related("listing", "listing__provider")
            .prefetch_related("listing__images")
            .order_by("-created_at")
        )
        return [f.listing for f in favorites if f.listing.is_publicly_visible]
