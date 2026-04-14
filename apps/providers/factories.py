import factory

from apps.accounts.factories import UserFactory

from .models import ProviderProfile


class ProviderProfileFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ProviderProfile
        django_get_or_create = ("user",)

    user = factory.SubFactory(UserFactory)
    business_name = factory.Sequence(lambda n: f"Business {n}")
    bio = factory.Faker("paragraph")
    public_email = factory.LazyAttribute(lambda o: f"contact-{o.business_name.lower().replace(' ', '-')}@example.com")
    public_phone = "+10000000000"
    whatsapp_number = ""
    instagram_handle = ""
    verification_state = ProviderProfile.VerificationState.PENDING
    # Default to "already onboarded" so factory-built profiles behave like a
    # real, post-wizard provider. Tests that exercise the wizard itself
    # should override ``onboarding_step`` explicitly.
    onboarding_step = ProviderProfile.ONBOARDING_COMPLETE
