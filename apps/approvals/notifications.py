"""Email notifications for moderation actions.

M12.5 upgrade: provider-state transitions now ship branded HTML via
``EmailMultiAlternatives`` so the approved/suspended notifications match
the email system introduced in M12. A plaintext fallback is kept so
no-HTML mail clients (and test harnesses) still receive a readable body.
"""
from __future__ import annotations

from django.conf import settings
from django.contrib.sites.models import Site
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import translation
from django.utils.html import strip_tags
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


def _recipient_language(user) -> str:
    """Preferred language for ``user`` — falls back to ``settings.LANGUAGE_CODE``.

    Reads ``user.profile.preferred_language`` (field lives on
    ``apps/accounts/models.UserProfile``). Duplicated from
    ``apps/inquiries/signals.py`` on purpose — a shared helper module is
    overkill for two identical 8-line functions.
    """
    try:
        lang = getattr(user.profile, "preferred_language", "") or ""
    except Exception:
        lang = ""
    return lang or settings.LANGUAGE_CODE


def notify_provider_state_change(profile: ProviderProfile, new_state: str) -> None:
    """Send a structured, branded email to the provider about a state change.

    Caller is expected to have already applied the transition; we don't
    re-validate the state here — we just describe what happened.
    """
    language = _recipient_language(profile.user)
    with translation.override(language):
        if new_state == ProviderProfile.VerificationState.APPROVED:
            subject = _("Your Qribo storefront is approved")
            template_name = "emails/provider_approved.html"
        elif new_state == ProviderProfile.VerificationState.SUSPENDED:
            subject = _("Your Qribo storefront is paused")
            template_name = "emails/provider_suspended.html"
        elif new_state == ProviderProfile.VerificationState.PENDING:
            # Not currently reachable through the state machine, but kept for
            # completeness if the lifecycle is ever extended.
            subject = _("Your Qribo profile is back under review")
            # Fall through with a plaintext-only message — no HTML template
            # needed for this rare transition.
            _send_plaintext_state_message(profile, subject, _(
                "Your provider profile has been moved back into the review queue."
            ))
            return
        else:
            return

        context = {
            "profile": profile,
            "public_url": _absolute_url(profile.get_absolute_url()),
            "dashboard_url": _absolute_url(reverse("providers:dashboard")),
        }
        html_body = render_to_string(template_name, context)
        text_body = strip_tags(html_body)

        msg = EmailMultiAlternatives(
            subject=str(subject),
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[profile.user.email],
        )
        msg.attach_alternative(html_body, "text/html")
        msg.send(fail_silently=True)


def _send_plaintext_state_message(profile: ProviderProfile, subject, line: str) -> None:
    """Minimal plaintext fallback used for rarely-reached transitions."""
    from django.core.mail import send_mail

    body_lines = [
        _("Hi %(name)s,") % {"name": profile.business_name},
        "",
        str(line),
        "",
        _("— The Qribo team"),
    ]
    send_mail(
        str(subject),
        "\n".join(str(l) for l in body_lines),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[profile.user.email],
        fail_silently=True,
    )
