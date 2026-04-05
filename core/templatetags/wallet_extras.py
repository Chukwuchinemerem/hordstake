from django import template

register = template.Library()

@register.filter
def split_coin(value):
    """Splits a string on '_' and returns the first part."""
    if isinstance(value, str):
        return value.split('_')[0]
    return value
