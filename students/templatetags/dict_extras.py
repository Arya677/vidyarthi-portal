from django import template

register = template.Library()

@register.filter
def dict_get(d, key):
    if not isinstance(d, dict):
        return None
    if key in d:
        return d.get(key)
    try:
        ikey = int(key)
        if ikey in d:
            return d.get(ikey)
    except (TypeError, ValueError):
        pass
    return d.get(str(key))

@register.filter
def get_range(value):
    try:
        return range(int(value))
    except (TypeError, ValueError):
        return []
