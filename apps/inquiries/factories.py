import factory

from apps.accounts.factories import UserFactory
from apps.listings.factories import ListingFactory

from .models import Inquiry


class InquiryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Inquiry

    customer = factory.SubFactory(UserFactory)
    listing = factory.SubFactory(ListingFactory)
    # provider is denormalised at view-create time; mirror that in the
    # factory so factories used in isolation stay coherent.
    provider = factory.LazyAttribute(lambda o: o.listing.provider)
    message = factory.Faker("paragraph")
    status = Inquiry.Status.NEW
