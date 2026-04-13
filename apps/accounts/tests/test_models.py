import pytest
from django.contrib.auth import get_user_model

from apps.accounts.factories import UserFactory

User = get_user_model()

pytestmark = pytest.mark.django_db


def test_user_uses_email_as_username():
    user = UserFactory(email="Customer@Example.com")
    # Manager normalises the domain portion on direct create_user, but factory assigns raw.
    assert user.email.lower().endswith("@example.com")
    assert user.check_password("pw-test-1234!")
    assert user.USERNAME_FIELD == "email"


def test_user_profile_auto_created_via_signal():
    user = UserFactory()
    assert hasattr(user, "profile")
    assert user.profile is not None
    assert user.profile.preferred_language == "fr"


def test_profile_not_duplicated_on_subsequent_saves():
    """Signal only creates on `created=True` — re-saving must not duplicate."""
    user = UserFactory()
    original_profile_id = user.profile.pk
    user.is_active = True
    user.save()
    user.refresh_from_db()
    assert user.profile.pk == original_profile_id


def test_profile_str_falls_back_to_email():
    user = UserFactory(email="nodisplay@example.com")
    # No display_name set -> __str__ falls back to email.
    assert str(user.profile) == "nodisplay@example.com"
    user.profile.display_name = "Aisha"
    user.profile.save()
    assert str(user.profile) == "Aisha"


def test_create_superuser_sets_flags():
    user = User.objects.create_superuser(email="root@example.com", password="pw!12345")
    assert user.is_staff is True
    assert user.is_superuser is True
    assert user.is_active is True


def test_create_superuser_rejects_non_staff():
    with pytest.raises(ValueError):
        User.objects.create_superuser(
            email="bad@example.com", password="pw!12345", is_staff=False
        )


def test_create_user_requires_email():
    with pytest.raises(ValueError):
        User.objects.create_user(email="", password="pw!12345")
