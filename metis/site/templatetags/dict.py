from django.template.defaultfilters import register


@register.filter(name="dict_key")
def dict_key(d: dict, k: str) -> str:
    """Return the given key from a dictionary."""
    try:
        return d.get(k, "")
    except Exception:
        return ""
