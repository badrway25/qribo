import factory

from apps.accounts.factories import UserFactory
from apps.listings.factories import ListingFactory

from .models import Inquiry, QuoteRequest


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


class QuoteRequestFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = QuoteRequest

    customer = factory.SubFactory(UserFactory)
    listing = factory.SubFactory(ListingFactory)
    provider = factory.LazyAttribute(lambda o: o.listing.provider)
    customer_email = factory.LazyAttribute(lambda o: o.customer.email)
    customer_name = ""
    customer_phone = ""
    preferred_contact_method = QuoteRequest.ContactMethod.EMAIL
    flexible_date = True
    currency_code = "EUR"
    message = factory.Faker("paragraph")
    status = QuoteRequest.Status.NEW
