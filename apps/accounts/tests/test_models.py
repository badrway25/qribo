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
