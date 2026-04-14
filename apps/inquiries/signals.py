from django.conf import settings
from django.contrib.sites.models import Site
from django.core.mail import send_mail
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.urls import reverse
from django.utils.translation import gettext as _

from .models import Inquiry, QuoteRequest


def _absolute_url(path: str) -> str:
    """Turn a URL path into an absolute URL using the Sites framework.

    In dev, `Site.objects.get_current().domain` is `example.com` by
    default — still better than a bare path because email clients won't
    render it as a clickable link otherwise. In prod, the Site row should
    be updated to the real domain.
    """
    try:
        domain = Site.objects.get_current().domain
    except Exception:
        domain = "example.com"
    scheme = "https" if getattr(settings, "ACCOUNT_DEFAULT_HTTP_PROTOCOL", "http") == "https" else "http"
    return f"{scheme}://{domain}{path}"


@receiver(post_save, sender=Inquiry)
def email_provider_on_new_inquiry(sender, instance: Inquiry, created: bool, **kwargs):
    """Notify the recipient provider when a new inquiry lands.

    Uses Django's `send_mail`, which falls through to whatever EMAIL_BACKEND
    is configured (console in dev, real SMTP later). Failures are silenced
    so a flaky email backend never blocks the user-facing inquiry-create
    flow — visibility for delivery issues is the email infrastructure's job.
    """
    if not created:
        return
    listing = instance.listing
    provider = instance.provider
    subject = _("New inquiry on your listing: %(title)s") % {"title": listing.title_en}
    body_lines = [
        _("Hi %(name)s,") % {"name": provider.business_name},
        "",
        _("You have a new inquiry from %(email)s on your listing:") % {
            "email": instance.customer.email
        },
        f"  {listing.title_en}",
        "",
        _("Message:"),
        instance.message,
        "",
        _("Manage all inquiries: %(url)s") % {
            "url": _absolute_url(reverse("inquiries:provider_inbox"))
        },
        "",
        _("— Souk"),
    ]
    send_mail(
        subject,
        "\n".join(body_lines),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[provider.user.email],
        fail_silently=True,
    )


@receiver(post_save, sender=QuoteRequest)
def email_provider_on_new_quote_request(sender, instance: QuoteRequest, created: bool, **kwargs):
    """Notify the provider when a new structured quote request lands.

    Body is more structured than the inquiry email — providers should be
    able to skim the key facts (event, date, headcount, budget, contact
    preference) without opening the dashboard.
    """
    if not created:
        return
    listing = instance.listing
    provider = instance.provider

    subject = _("New quote request: %(title)s") % {"title": listing.title_en}

    # Build the structured body. Only include fields the customer filled in.
    rows: list[str] = []
    if instance.event_id:
        rows.append(f"  Event: {instance.event.name_en}")
    if instance.category_id:
        rows.append(f"  Category: {instance.category.name_en}")
    if instance.event_date:
        date_str = instance.event_date.isoformat()
        flex = " (flexible)" if instance.flexible_date else ""
        rows.append(f"  Date: {date_str}{flex}")
    elif instance.flexible_date:
        rows.append("  Date: flexible")
    if instance.guest_count:
        rows.append(f"  Guests: {instance.guest_count}")
    if instance.has_budget:
        rows.append(f"  Budget: {instance.budget_summary}")
    rows.append(
        f"  Preferred contact: {instance.get_preferred_contact_method_display()} "
        f"({_contact_value(instance)})"
    )

    body_lines = [
        _("Hi %(name)s,") % {"name": provider.business_name},
        "",
        _("You have a new quote request from %(name)s on your listing:") % {
            "name": instance.customer_name or instance.customer.email,
        },
        f"  {listing.title_en}",
        "",
        _("Key facts:"),
        *rows,
        "",
        _("Message:"),
        instance.message,
        "",
        _("Open in your inbox: %(url)s") % {
            "url": _absolute_url(reverse("inquiries:provider_quote_inbox"))
        },
        "",
        _("— Souk"),
    ]
    send_mail(
        subject,
        "\n".join(body_lines),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[provider.user.email],
        fail_silently=True,
    )


def _contact_value(qr: "QuoteRequest") -> str:
    """The contact channel value matching the customer's preferred method."""
    if qr.preferred_contact_method == QuoteRequest.ContactMethod.EMAIL:
        return qr.customer_email
    if qr.preferred_contact_method == QuoteRequest.ContactMethod.PHONE:
        return qr.customer_phone or qr.customer_email
    if qr.preferred_contact_method == QuoteRequest.ContactMethod.WHATSAPP:
        return qr.customer_phone or qr.customer_email
    return qr.customer_email
