import factory
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password

from .models import UserProfile

User = get_user_model()

TEST_PASSWORD = "pw-test-1234!"


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User
        django_get_or_create = ("email",)

    email = factory.Sequence(lambda n: f"user{n}@example.com")
    # Hash the password at kwargs-assembly time so it's persisted in the
    # initial INSERT. Using PostGenerationMethodCall("set_password", ...)
    # leaves the DB copy with an empty password (the post-gen hook mutates
    # the in-memory instance only), which breaks both real authenticate()
    # calls and force_login()'s session-auth-hash invariant.
    password = factory.LazyFunction(lambda: make_password(TEST_PASSWORD))
    is_active = True


class UserProfileFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = UserProfile
        django_get_or_create = ("user",)

    user = factory.SubFactory(UserFactory)
    display_name = factory.Faker("name")
    preferred_language = "fr"
