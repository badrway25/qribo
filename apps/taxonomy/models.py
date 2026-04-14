from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel
from apps.core.utils import DEFAULT_LANGS, localised, unique_slugify


class TaxonomyNode(TimeStampedModel):
    """Shared base for Event and Category.

    Separate per-language `name_*` / `description_*` fields are the MVP
    i18n approach — simple to query, no extra dependencies, and easy to
    swap for `django-modeltranslation` later without a data migration.
    """

    LANGS = DEFAULT_LANGS  # ("fr","it","ar","en","es")

    slug = models.SlugField(max_length=120, unique=True, allow_unicode=False)

    # English remains required as the canonical fallback / data backbone.
    # Every other language is optional and resolved by `apps.core.utils.localised`.
    name_en = models.CharField(_("name (EN)"), max_length=120)
    name_fr = models.CharField(_("name (FR)"), max_length=120, blank=True)
    name_it = models.CharField(_("name (IT)"), max_length=120, blank=True)
    name_ar = models.CharField(_("name (AR)"), max_length=120, blank=True)
    name_es = models.CharField(_("name (ES)"), max_length=120, blank=True)

    description_en = models.TextField(_("description (EN)"), blank=True)
    description_fr = models.TextField(_("description (FR)"), blank=True)
    description_it = models.TextField(_("description (IT)"), blank=True)
    description_ar = models.TextField(_("description (AR)"), blank=True)
    description_es = models.TextField(_("description (ES)"), blank=True)

    is_active = models.BooleanField(_("active"), default=True)
    order = models.PositiveIntegerField(_("order"), default=0)

    class Meta:
        abstract = True
        ordering = ["order", "name_en"]

    def __str__(self) -> str:
        return self.name_en

    def save(self, *args, **kwargs):
        if not self.slug and self.name_en:
            unique_slugify(self, self.name_en)
        super().save(*args, **kwargs)

    @property
    def name(self) -> str:
        return localised(self, "name", self.LANGS)

    @property
    def description(self) -> str:
        return localised(self, "description", self.LANGS)


class Event(TaxonomyNode):
    """A life/faith event hub (group or specific event).

    `group` is self-referential: null → this is a top-level group; set →
    this is a specific event under that group (two-level hierarchy, per
    `docs/information_architecture.md`).
    """

    group = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="children",
        limit_choices_to={"group__isnull": True},
        verbose_name=_("group"),
    )

    class Meta(TaxonomyNode.Meta):
        verbose_name = _("event")
        verbose_name_plural = _("events")

    @property
    def is_group(self) -> bool:
        return self.group_id is None

    def get_absolute_url(self) -> str:
        return reverse("taxonomy:event_detail", kwargs={"slug": self.slug})


class Category(TaxonomyNode):
    """A need-based category (top-level or sub-category).

    `parent` is self-referential: null → top-level; set → sub-category.
    Two-level hierarchy matches the IA spec.

    `applies_to` is an admin-curation hint (product / service / both);
    it does not yet restrict listings — that's an M3+ concern.
    """

    class AppliesTo(models.TextChoices):
        PRODUCT = "product", _("Products")
        SERVICE = "service", _("Services")
        BOTH = "both", _("Products & services")

    parent = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="children",
        limit_choices_to={"parent__isnull": True},
        verbose_name=_("parent"),
    )
    applies_to = models.CharField(
        _("applies to"),
        max_length=16,
        choices=AppliesTo.choices,
        default=AppliesTo.BOTH,
    )

    class Meta(TaxonomyNode.Meta):
        verbose_name = _("category")
        verbose_name_plural = _("categories")

    @property
    def is_top_level(self) -> bool:
        return self.parent_id is None

    def get_absolute_url(self) -> str:
        return reverse("taxonomy:category_detail", kwargs={"slug": self.slug})
