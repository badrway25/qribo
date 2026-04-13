import factory

from apps.providers.factories import ProviderProfileFactory

from .models import Listing, ListingImage


class ListingFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Listing

    provider = factory.SubFactory(ProviderProfileFactory)
    title_en = factory.Sequence(lambda n: f"Listing {n}")
    description_en = factory.Faker("paragraph")
    listing_type = Listing.Type.SERVICE
    state = Listing.State.DRAFT
    price_amount = None
    currency_code = "GBP"


class ListingImageFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ListingImage

    listing = factory.SubFactory(ListingFactory)
    image = factory.django.ImageField(width=1, height=1, color="blue")
    alt_text = factory.Faker("sentence", nb_words=4)
    order = 0
