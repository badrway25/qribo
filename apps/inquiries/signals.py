"""Inquiry + quote-request transactional email senders.

M12.5: upgraded to branded HTML via ``EmailMultiAlternatives`` so the
provider/customer notifications match the email visual system introduced
in M12 (premium base template + serif wordmark + accent-gold eyebrow).
Plaintext fallback is preserved — we strip tags from the rendered HTML.
"""
from django.conf import settings
from django.contrib.sites.models import Site
from django.core.mail import EmailMultiAlternatives
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.html import strip_tags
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


def _send_branded(
    *,
    subject: str,
    template: str,
    context: dict,
    to: list[str],
) -> None:
    """Render ``template`` as HTML, strip it to text for fallback, send."""
    html_body = render_to_string(template, context)
    text_body = strip_tags(html_body)
    msg = EmailMultiAlternatives(
        subject=str(subject),
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=to,
    )
    msg.attach_alternative(html_body, "text/html")
    msg.send(fail_silently=True)


@receiver(post_save, sender=Inquiry)
def email_provider_on_new_inquiry(sender, instance: Inquiry, created: bool, **kwargs):
    """Notify the recipient provider when a new inquiry lands."""
    if not created:
        return
    listing = instance.listing
    provider = instance.provider
    subject = _("New inquiry on your listing: %(title)s") % {"title": listing.title_en}
    _send_branded(
        subject=subject,
        template="emails/inquiry_new.html",
        context={
            "inquiry": instance,
            "listing": listing,
            "provider": provider,
            "inbox_url": _absolute_url(reverse("inquiries:provider_inbox")),
        },
        to=[provider.user.email],
    )


@receiver(post_save, sender=QuoteRequest)
def email_provider_on_new_quote_request(sender, instance: QuoteRequest, created: bool, **kwargs):
    """Notify the provider when a new structured quote request lands."""
    if not created:
        return
    listing = instance.listing
    provider = instance.provider

    # Key-facts rows: only include what the customer filled in.
    key_facts: list[tuple[str, str]] = []
    if instance.event_id:
        key_facts.append((str(_("Event")), instance.event.name_en))
    if instance.category_id:
        key_facts.append((str(_("Category")), instance.category.name_en))
    if instance.event_date:
        date_str = instance.event_date.isoformat()
        if instance.flexible_date:
            date_str = f"{date_str} ({_('flexible')})"
        key_facts.append((str(_("Date")), date_str))
    elif instance.flexible_date:
        key_facts.append((str(_("Date")), str(_("flexible"))))
    if instance.guest_count:
        key_facts.append((str(_("Guests")), str(instance.guest_count)))
    if instance.has_budget:
        key_facts.append((str(_("Budget")), instance.budget_summary))
    key_facts.append((
        str(_("Preferred contact")),
        f"{instance.get_preferred_contact_method_display()} ({_contact_value(instance)})",
    ))

    subject = _("New quote request: %(title)s") % {"title": listing.title_en}
    _send_branded(
        subject=subject,
        template="emails/quote_new.html",
        context={
            "quote_request": instance,
            "listing": listing,
            "provider": provider,
            "display_name": instance.customer_name or instance.customer.email,
            "key_facts": key_facts,
            "inbox_url": _absolute_url(reverse("inquiries:provider_quote_inbox")),
        },
        to=[provider.user.email],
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


def email_customer_on_quote_response(qr: QuoteRequest) -> None:
    """M9 — notify the customer that the provider has responded.

    Triggered explicitly from ``QuoteRequestRespondView`` after
    ``QuoteRequest.record_response`` saves; not via post_save because
    field-level signal logic would be more fragile than a direct call.
    """
    listing = qr.listing
    provider = qr.provider
    subject = _("Reply from %(name)s on your quote request") % {"name": provider.business_name}
    response_label = qr.get_response_type_display() or _("Sent a reply")

    _send_branded(
        subject=subject,
        template="emails/quote_replied.html",
        context={
            "quote_request": qr,
            "listing": listing,
            "provider": provider,
            "customer_display": qr.customer_name or qr.customer.email,
            "response_label": response_label,
            "follow_up_date": qr.follow_up_date.isoformat() if qr.follow_up_date else None,
            "url": _absolute_url(reverse("inquiries:my_quote_requests")),
        },
        to=[qr.customer.email],
    )
