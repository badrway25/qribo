import factory

from apps.accounts.factories import UserFactory
from apps.listings.factories import ListingFactory

from .models import Favorite


class FavoriteFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Favorite
        django_get_or_create = ("user", "listing")

    user = factory.SubFactory(UserFactory)
    listing = factory.SubFactory(ListingFactory)
