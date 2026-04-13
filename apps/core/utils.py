from django.db.models import Model, QuerySet
from django.utils.text import slugify


def unique_slugify(
    instance: Model,
    value: str,
    slug_field_name: str = "slug",
    queryset: QuerySet | None = None,
) -> str:
    """Generate a unique slug for ``instance`` derived from ``value``.

    Assigns the slug to the instance and returns it. Resolves collisions by
    appending an incrementing ``-N`` suffix. Excludes the instance itself when
    updating an existing row.
    """
    base = slugify(value, allow_unicode=True) or "item"
    slug = base
    manager = instance.__class__._default_manager
    qs = queryset if queryset is not None else manager.all()
    if instance.pk:
        qs = qs.exclude(pk=instance.pk)
    n = 2
    while qs.filter(**{slug_field_name: slug}).exists():
        slug = f"{base}-{n}"
        n += 1
    setattr(instance, slug_field_name, slug)
    return slug
