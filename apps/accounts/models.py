from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel

from .managers import UserManager


class User(AbstractBaseUser, PermissionsMixin):
    """Email-login user. Username is intentionally absent."""

    email = models.EmailField(_("email address"), unique=True)
    is_staff = models.BooleanField(_("staff status"), default=False)
    is_active = models.BooleanField(_("active"), default=True)
    date_joined = models.DateTimeField(_("date joined"), default=timezone.now)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    objects = UserManager()

    class Meta:
        verbose_name = _("user")
        verbose_name_plural = _("users")
        ordering = ["-date_joined"]

    def __str__(self) -> str:
        return self.email

    def get_full_name(self) -> str:
        return getattr(self.profile, "display_name", "") or self.email

    def get_short_name(self) -> str:
        return self.get_full_name().split(" ")[0]


class UserProfile(TimeStampedModel):
    """1:1 profile for the custom User. Created automatically via signal."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    display_name = models.CharField(_("display name"), max_length=80, blank=True)
    avatar = models.ImageField(_("avatar"), upload_to="avatars/", blank=True, null=True)
    preferred_language = models.CharField(
        _("preferred language"),
        max_length=8,
        choices=settings.LANGUAGES,
        default=settings.LANGUAGE_CODE,
    )

    class Meta:
        verbose_name = _("user profile")
        verbose_name_plural = _("user profiles")

    def __str__(self) -> str:
        return self.display_name or self.user.email

    @property
    def greeting_name(self) -> str:
        """Short, human-friendly name for headings and greetings.

        Prefers `display_name` when set; otherwise returns the local-part of
        the email (the bit before `@`), title-cased. Never exposes the full
        email address in user-visible headings.
        """
        if (self.display_name or "").strip():
            return self.display_name.strip()
        local = self.user.email.split("@", 1)[0]
        # "aisha.hassan" → "Aisha.Hassan"; "customer" → "Customer".
        return local.replace(".", " ").replace("_", " ").title()
