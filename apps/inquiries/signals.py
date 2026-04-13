from django.conf import settings
from django.core.mail import send_mail
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.urls import reverse
from django.utils.translation import gettext as _

from .models import Inquiry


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
            "url": reverse("inquiries:provider_inbox")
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
