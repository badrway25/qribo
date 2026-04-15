"""M9.1 — imagery diversity + EUR consistency + tile fallback tests."""
from __future__ import annotations

from pathlib import Path

import pytest
from django.conf import settings
from django.template.loader import render_to_string

from apps.listings.factories import ListingFactory
from apps.listings.models import Listing
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile
from apps.taxonomy.models import Category

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# A — New M9.1 photos exist on disk
# ---------------------------------------------------------------------------
def test_m91_new_photos_shipped():
    """Two new curated photos must be present on disk."""
    base = Path(settings.BASE_DIR) / "static" / "img" / "curated"
    assert (base / "family" / "outdoor.jpg").is_file()
    assert (base / "food" / "plated.jpg").is_file()


# ---------------------------------------------------------------------------
# B — Seed demo uses diverse covers (no two of the 10 listings share a cover)
#     where avoidable
# ---------------------------------------------------------------------------
def test_demo_seed_covers_are_reasonably_diverse():
    """Count how many demo listings share the same cover path. Two listings
    sharing a photo is tolerable; three+ is repeated-cover fatigue."""
    from apps.providers.management.commands.seed_demo import LISTINGS
    from collections import Counter

    covers = [l["cover"] for l in LISTINGS if l.get("cover")]
    counts = Counter(covers)
    # Before M9.1: bouquet.jpg used 3x, sunset.jpg used 2x.
    # After M9.1: bouquet.jpg used 2x, sunset.jpg used 1x; each a single pair
    # at worst. Assert no cover is used 3+ times.
    for path, n in counts.items():
        assert n <= 2, f"{path} repeats {n}× — diversify further"


# ---------------------------------------------------------------------------
# C — EUR remains the model default
# ---------------------------------------------------------------------------
def test_listing_default_currency_is_eur():
    assert Listing._meta.get_field("currency_code").default == "EUR"


def test_quote_request_default_currency_is_eur():
    from apps.inquiries.models import QuoteRequest
    assert QuoteRequest._meta.get_field("currency_code").default == "EUR"


def test_factory_listings_render_with_euro_symbol(client):
    """Freshly-built listing carries EUR; display_price uses the € symbol."""
    provider = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED,
    )
    listing = ListingFactory(
        provider=provider, price_amount=250, currency_code="EUR",
    )
    listing.categories.add(Category.objects.create(name_en=f"C{listing.pk}"))
    from apps.listings.factories import ListingImageFactory
    ListingImageFactory(listing=listing)
    listing.transition_to(Listing.State.PUBLISHED)
    resp = client.get(listing.get_absolute_url())
    assert resp.status_code == 200
    assert "€250".encode() in resp.content


# ---------------------------------------------------------------------------
# D — Listing tile topic-image fallback (no-cover case)
# ---------------------------------------------------------------------------
def test_listing_tile_without_cover_falls_back_to_topic_image():
    """M9.1: a published listing with no images uploaded should still render
    a themed image (via topic_image) rather than the generic sand placeholder."""
    provider = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED,
    )
    listing = ListingFactory(provider=provider)
    cat = Category.objects.create(name_en="Food & Catering", slug="food-and-catering-m91")
    listing.categories.add(cat)
    # No images added — so listing.cover_image is None.
    rendered = render_to_string(
        "partials/_listing_tile.html",
        {"listing": listing},
    )
    # The food-and-catering slug contains "food" → mezze.jpg via imagery.py.
    assert "curated/food" in rendered
    # Should NOT fall through to the generic sand placeholder.
    assert "placeholders/tile-sand.svg" not in rendered