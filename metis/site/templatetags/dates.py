from django.template.defaultfilters import register


@register.filter(name="hm_to_text")
def hm_to_text(value: str) -> str:
    """Convert a HH:mm string to 'HH uur mm min'."""
    if not value:
        return ""
    try:
        hours, minutes = map(int, value.split(":"))
        return f"{hours} uur {minutes} min"
    except ValueError:
        return "Ongeldige tijdsindeling"
