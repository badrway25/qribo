from django.apps import AppConfig


class ApprovalsConfig(AppConfig):
    """Staff-only operational surfaces for moderation work.

    Pure view-layer app — no models. Composes ``ProviderProfile`` data with
    moderation actions (approve, suspend) and an email-notification helper.
    Mounted at ``/admin/approvals/`` so it sits alongside Django admin
    without colliding with it.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.approvals"
