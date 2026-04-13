from django.db import models


class TimeStampedModel(models.Model):
    """Abstract base model that provides created_at / updated_at fields.

    Use as a mixin on any model that benefits from automatic timestamps.
    """

    created_at = models.DateTimeField(auto_now_add=True, editable=False)
    updated_at = models.DateTimeField(auto_now=True, editable=False)

    class Meta:
        abstract = True
