"""Email notifications for moderation actions.

Mirrors the structure of ``apps/inquiries/signals.py``: ``send_mail`` with
``fail_silently=True`` so a flaky SMTP backend never blocks the staff
moderation flow. Body copy is structured (key facts, next steps) rather
than a raw status flip.
"""
from __future__ import annotations

from django.conf import settings
from django.contrib.sites.models import Site
from django.core.mail import send_mail
from django.urls import reverse
from django.utils.translation import gettext as _

from apps.providers.models import ProviderProfile


def _absolute_url(path: str) -> str:
    """Same convention as inquiries/signals._absolute_url — Sites framework
    fronts the domain so links in emails are clickable."""
    try:
        domain = Site.objects.get_current().domain
    except Exception:
        domain = "example.com"
    scheme = "https" if getattr(settings, "ACCOUNT_DEFAULT_HTTP_PROTOCOL", "http") == "https" else "http"
    return f"{scheme}://{domain}{path}"


def notify_provider_state_change(profile: ProviderProfile, new_state: str) -> None:
    """Send a structured email to the provider about an approval-state change.

    Caller is expected to have already applied the transition; we don't
    re-validate the state here — we just describe what happened.
    """
    if new_state == ProviderProfile.VerificationState.APPROVED:
        subject = _("Your Souk profile is approved")
        body_lines = [
            _("Hi %(name)s,") % {"name": profile.business_name},
            "",
            _(
                "Great news — your provider profile has just been approved by our team. "
                "Your business is now visible on Souk."
            ),
            "",
            _("What you can do now:"),
            _("  • Polish your listings and add more photos."),
            _("  • Reply to inquiries and quote requests directly from your dashboard."),
            _("  • Share your public page with customers."),
            "",
            _("Public page: %(url)s") % {"url": _absolute_url(profile.get_absolute_url())},
            _("Dashboard: %(url)s") % {"url": _absolute_url(reverse("providers:dashboard"))},
            "",
            _("— The Souk team"),
        ]
    elif new_state == ProviderProfile.VerificationState.SUSPENDED:
        subject = _("Your Souk profile has been suspended")
        body_lines = [
            _("Hi %(name)s,") % {"name": profile.business_name},
            "",
            _(
                "Your provider profile has been suspended and is no longer visible "
                "to customers. This is reversible — please reply to this email so "
                "we can help you sort it out."
            ),
            "",
            _("Dashboard: %(url)s") % {"url": _absolute_url(reverse("providers:dashboard"))},
            "",
            _("— The Souk team"),
        ]
    elif new_state == ProviderProfile.VerificationState.PENDING:
        # Not currently reachable through the state machine, but kept for
        # completeness if the lifecycle is ever extended.
        subject = _("Your Souk profile is back under review")
        body_lines = [
            _("Hi %(name)s,") % {"name": profile.business_name},
            "",
            _("Your provider profile has been moved back into the review queue."),
            "",
            _("— The Souk team"),
        ]
    else:
        # Unknown state — don't send anything.
        return

    send_mail(
        str(subject),
        "\n".join(str(line) for line in body_lines),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[profile.user.email],
        fail_silently=True,
    )
