import factory

from apps.accounts.factories import UserFactory
from apps.providers.factories import ProviderProfileFactory

from .models import Review


class ReviewFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Review

    customer = factory.SubFactory(UserFactory)
    provider = factory.SubFactory(ProviderProfileFactory)
    listing = None
    rating = 5
    body = factory.Faker("paragraph")
    status = Review.Status.PENDING
