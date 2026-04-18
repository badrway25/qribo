"""M12.5 — listing city picker, branded provider-state + inquiry emails,
onboarding review clarity, CityRequest admin helper, font preload."""
from __future__ import annotations

from pathlib import Path

import pytest
from django.conf import settings
from django.core import mail
from django.core.management import call_command
from django.template.loader import render_to_string
from django.urls import reverse

from apps.listings.models import Listing
from apps.markets.models import CityRequest
from apps.providers.models import ProviderProfile, ServiceArea

pytestmark = pytest.mark.django_db


@pytest.fixture
def seeded():
    call_command("seed_taxonomy")
    call_command("seed_demo", "--no-images")
    Listing.objects.all().update(state=Listing.State.PUBLISHED)


# ---------------------------------------------------------------------------
# A — Listing.service_areas: optional per-listing city override
# ---------------------------------------------------------------------------
def test_listing_has_service_areas_m2m(seeded):
    listing = Listing.objects.first()
    # The field exists and defaults to empty.
    assert listing.service_areas.count() == 0


def test_effective_service_areas_falls_back_to_provider(seeded):
    listing = Listing.objects.first()
    # With no per-listing override, effective = provider.service_areas.
    provider_slugs = set(listing.provider.service_areas.values_list("slug", flat=True))
    effective_slugs = set(listing.effective_service_areas.values_list("slug", flat=True))
    assert effective_slugs == provider_slugs


def test_effective_service_areas_overrides_when_listing_has_own(seeded):
    listing = Listing.objects.first()
    brussels = ServiceArea.objects.get(slug="brussels")
    listing.service_areas.set([brussels])
    # Now effective is just the listing's narrower set, not the provider's.
    assert list(listing.effective_service_areas.values_list("slug", flat=True)) == [
        "brussels"
    ]


# ---------------------------------------------------------------------------
# B — Listing form includes the remote city picker
# ---------------------------------------------------------------------------
def test_listing_form_has_service_areas_field():
    from apps.listings.forms import ListingForm

    form = ListingForm()
    assert "service_areas" in form.fields


def test_listing_form_service_areas_field_uses_tom_select_cities_class():
    from apps.listings.forms import ListingForm

    form = ListingForm()
    widget = form.fields["service_areas"].widget
    assert "tom-select-cities" in widget.attrs.get("class", "")


def test_listing_form_unbound_has_empty_service_areas_queryset():
    """Unbound form should not render 1500+ option rows — queryset is empty."""
    from apps.listings.forms import ListingForm

    form = ListingForm()
    assert form.fields["service_areas"].queryset.count() == 0


def test_listing_form_bound_validates_against_full_queryset(seeded):
    """Bound (POSTed) form accepts any active ServiceArea PK."""
    from apps.listings.forms import ListingForm

    listing = Listing.objects.first()
    brussels = ServiceArea.objects.get(slug="brussels")
    data = {
        "title_en": listing.title_en,
        "title_fr": listing.title_fr,
        "title_it": listing.title_it or "",
        "title_ar": listing.title_ar or "",
        "title_es": listing.title_es or "",
        "description_en": listing.description_en,
        "description_fr": listing.description_fr,
        "description_it": listing.description_it or "",
        "description_ar": listing.description_ar or "",
        "description_es": listing.description_es or "",
        "listing_type": listing.listing_type,
        "price_amount": listing.price_amount or "",
        "currency_code": listing.currency_code,
        "events": list(listing.events.values_list("pk", flat=True)),
        "categories": list(listing.categories.values_list("pk", flat=True)),
        "service_areas": [brussels.pk],
        "universes": [],
    }
    form = ListingForm(data=data, instance=listing)
    assert form.is_valid(), form.errors


# ---------------------------------------------------------------------------
# C — Branded provider-state email templates
# ---------------------------------------------------------------------------
def test_provider_approved_email_template_renders(seeded):
    profile = ProviderProfile.objects.first()
    body = render_to_string(
        "emails/provider_approved.html",
        {
            "profile": profile,
            "public_url": "https://qribo.local/providers/x/",
            "dashboard_url": "https://qribo.local/dashboard/",
        },
    )
    assert "approved" in body.lower() or "approuvé" in body.lower()
    assert "https://qribo.local/providers/x/" in body
    assert "Qribo" in body  # brand wordmark from the base


def test_provider_suspended_email_template_renders(seeded):
    profile = ProviderProfile.objects.first()
    body = render_to_string(
        "emails/provider_suspended.html",
        {
            "profile": profile,
            "public_url": "https://qribo.local/providers/x/",
            "dashboard_url": "https://qribo.local/dashboard/",
        },
    )
    assert "paused" in body.lower() or "pause" in body.lower()


def test_notify_provider_state_change_sends_multipart_email(seeded):
    """Approval notification sends both plaintext + HTML alternatives."""
    from apps.approvals.notifications import notify_provider_state_change

    profile = ProviderProfile.objects.first()
    mail.outbox = []
    notify_provider_state_change(
        profile, ProviderProfile.VerificationState.APPROVED
    )
    assert len(mail.outbox) == 1
    msg = mail.outbox[0]
    # Multipart: body = text, html = alternative[0]
    assert msg.alternatives
    html_body, mimetype = msg.alternatives[0]
    assert mimetype == "text/html"
    assert "Qribo" in html_body


def test_notify_provider_state_change_suspended_uses_html(seeded):
    from apps.approvals.notifications import notify_provider_state_change

    profile = ProviderProfile.objects.first()
    mail.outbox = []
    notify_provider_state_change(
        profile, ProviderProfile.VerificationState.SUSPENDED
    )
    assert len(mail.outbox) == 1
    assert mail.outbox[0].alternatives
    assert mail.outbox[0].alternatives[0][1] == "text/html"


def test_notify_provider_state_change_pending_uses_plaintext(seeded):
    from apps.approvals.notifications import notify_provider_state_change

    profile = ProviderProfile.objects.first()
    mail.outbox = []
    notify_provider_state_change(
        profile, ProviderProfile.VerificationState.PENDING
    )
    assert len(mail.outbox) == 1
    # Rare transition — plaintext only.
    assert not mail.outbox[0].alternatives


# ---------------------------------------------------------------------------
# D — Inquiry + quote emails now send branded HTML
# ---------------------------------------------------------------------------
def test_new_inquiry_sends_branded_html(seeded):
    from apps.inquiries.models import Inquiry
    from apps.inquiries.signals import _localized_title
    from django.contrib.auth import get_user_model

    User = get_user_model()
    user = User.objects.create_user(email="buyer@example.com", password="x")
    listing = Listing.objects.first()
    mail.outbox = []
    Inquiry.objects.create(
        customer=user,
        provider=listing.provider,
        listing=listing,
        message="Hello, can you do a walima for 150 people?",
    )
    assert len(mail.outbox) == 1
    msg = mail.outbox[0]
    assert msg.alternatives
    html_body, mimetype = msg.alternatives[0]
    assert mimetype == "text/html"
    assert "Hello, can you do a walima" in html_body
    expected_title = _localized_title(listing, "fr")
    assert expected_title in html_body


def test_new_quote_request_sends_branded_html(seeded):
    from apps.inquiries.models import QuoteRequest
    from django.contrib.auth import get_user_model

    User = get_user_model()
    user = User.objects.create_user(email="buyer2@example.com", password="x")
    listing = Listing.objects.first()
    mail.outbox = []
    QuoteRequest.objects.create(
        customer=user,
        provider=listing.provider,
        listing=listing,
        message="Need a quote for 200 guests.",
        customer_name="Amine B.",
        customer_email="buyer2@example.com",
        guest_count=200,
        preferred_contact_method=QuoteRequest.ContactMethod.EMAIL,
    )
    assert len(mail.outbox) == 1
    msg = mail.outbox[0]
    assert msg.alternatives
    html_body, _ = msg.alternatives[0]
    assert "Amine B." in html_body
    assert "200" in html_body


def test_customer_on_quote_response_sends_branded_html(seeded):
    from apps.inquiries.models import QuoteRequest
    from apps.inquiries.signals import email_customer_on_quote_response
    from django.contrib.auth import get_user_model

    User = get_user_model()
    user = User.objects.create_user(email="buyer3@example.com", password="x")
    listing = Listing.objects.first()
    qr = QuoteRequest.objects.create(
        customer=user,
        provider=listing.provider,
        listing=listing,
        message="x",
        customer_name="Yassine",
        customer_email="buyer3@example.com",
        preferred_contact_method=QuoteRequest.ContactMethod.EMAIL,
    )
    qr.response_message = "Happy to help — here's my proposal."
    qr.response_type = QuoteRequest.ResponseType.ESTIMATE
    qr.save()

    mail.outbox = []
    email_customer_on_quote_response(qr)
    assert len(mail.outbox) == 1
    msg = mail.outbox[0]
    assert msg.alternatives
    html_body, _ = msg.alternatives[0]
    assert "Happy to help" in html_body


# ---------------------------------------------------------------------------
# E — Onboarding review step renders the approval checklist
# ---------------------------------------------------------------------------
def test_build_approval_status_is_exported_at_module_level():
    from apps.providers.views import build_approval_status

    assert callable(build_approval_status)


def test_onboarding_review_step_renders_checklist_before_submit(client, seeded):
    from django.contrib.auth import get_user_model

    profile = ProviderProfile.objects.first()
    # Put the profile mid-wizard (step 5 = review), so the StepView allows it.
    profile.onboarding_step = 4
    profile.save()
    User = get_user_model()
    user = profile.user
    client.force_login(user)

    resp = client.get(reverse("providers:onboarding_review"))
    assert resp.status_code == 200
    body = resp.content.decode()
    # Checklist + turnaround copy from the new block.
    assert (
        "Before your listings go public" in body
        or "Avant que vos annonces soient publiques" in body
    )
    assert "1–2 business days" in body or "jours ouvrables" in body


# ---------------------------------------------------------------------------
# F — CityRequest admin "open as ServiceArea" helper
# ---------------------------------------------------------------------------
def test_city_request_admin_open_redirects_and_acknowledges(admin_client):
    req = CityRequest.objects.create(
        slug="tournai",
        display_name="Tournai",
        country="be",
    )
    assert req.acknowledged_at is None

    url = reverse(
        "admin:markets_cityrequest_open_as_service_area",
        args=[req.pk],
    )
    resp = admin_client.get(url)
    assert resp.status_code == 302
    target = resp["Location"]
    # Pre-fills the ServiceArea add form with the request's data.
    assert "/admin/providers/servicearea/add/" in target
    assert "slug=tournai" in target
    assert "name=Tournai" in target
    assert "country=be" in target
    assert "kind=city" in target

    req.refresh_from_db()
    assert req.acknowledged_at is not None


# ---------------------------------------------------------------------------
# G — Font preload: both latin AND latin-ext woff2 files are linked
# ---------------------------------------------------------------------------
def test_base_template_preloads_latin_and_latin_ext(client, seeded):
    """M13 — dropped <link rel=preload> for woff2 fonts (the chain produced
    "preloaded but not used" console warnings on every cold load because the
    browser couldn't bind preloads to the @font-face rules in time). Both
    latin and latin-ext woff2 files still ship via @font-face in the compiled
    tailwind.css; on-disk presence guarded by test_font_latin_ext_files_exist_on_disk
    and CSS reference guarded by test_compiled_css_references_self_hosted_fonts
    in test_m119.py. This test now locks the M13 cleanup."""
    resp = client.get("/")
    body = resp.content.decode()
    # Font-specific preload links must not be present in the rendered HTML.
    # (No <link rel="preload" ... type="font/woff2"> for any of the woff2 files.)
    import re
    font_preload_pattern = re.compile(r'<link[^>]+rel="preload"[^>]+fonts/\S+\.woff2')
    assert font_preload_pattern.search(body) is None, (
        "M13 expected no <link rel=preload> for woff2 fonts; found one in body"
    )


def test_font_latin_ext_files_exist_on_disk():
    for path in ("fonts/fraunces-1.woff2", "fonts/inter-5.woff2"):
        p = Path(settings.BASE_DIR) / "static" / path
        assert p.is_file()
