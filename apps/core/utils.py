from django.db.models import Model, QuerySet
from django.utils.text import slugify
from django.utils.translation import get_language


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


# Default fallback chain for any translated structured-content field on this
# project. Tuple order matters — see `localised()` for the resolution order.
DEFAULT_LANGS: tuple[str, ...] = ("fr", "it", "ar", "en", "es")


def localised(instance: Model, field: str, langs: tuple[str, ...] = DEFAULT_LANGS) -> str:
    """Return a translated field on ``instance`` honouring the active language.

    Resolution order:
        1. The active language (from ``django.utils.translation.get_language``)
        2. French (the project's editorial default)
        3. English (the canonical fallback / data backbone)
        4. Any remaining configured language with a non-empty value

    Returns ``""`` if every translation is empty. Never raises on missing
    languages — `getattr` defaults to None and is filtered out.

    The ``langs`` tuple lets a model declare a subset (or superset) of
    languages it actually has columns for.
    """
    active = (get_language() or "fr")[:2]
    chain: list[str] = []
    if active in langs:
        chain.append(active)
    for fb in ("fr", "en"):
        if fb in langs and fb not in chain:
            chain.append(fb)
    for code in langs:
        if code not in chain:
            chain.append(code)
    for code in chain:
        value = getattr(instance, f"{field}_{code}", None)
        if value:
            return value
    return ""
