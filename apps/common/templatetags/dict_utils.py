"""Small dict helpers for templates.

Django templates can't do ``mydict[key]`` when ``key`` is a variable; you have
to go through a filter. These are those filters.
"""
from django import template

register = template.Library()


@register.filter
def get_item(mapping, key):
    """Return ``mapping[key]`` or ``None`` — silent on missing keys."""
    if mapping is None:
        return None
    try:
        return mapping.get(key)
    except AttributeError:
        try:
            return mapping[key]
        except (KeyError, TypeError):
            return None
