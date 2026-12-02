from django import template

register = template.Library()


@register.filter
def split(value, delimiter=','):
    return value.split(delimiter)


@register.filter
def split_pairs(value, delimiters='|,'):
    """Split 'a,b|c,d|...' into [['a','b'], ['c','d'], ...] for use in for loops."""
    outer, inner = delimiters[0], delimiters[1]
    return [item.split(inner, 1) for item in value.split(outer)]
