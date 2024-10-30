from django import template
from django.utils.safestring import mark_safe
from markdown import markdown

from metis.utils.html import sanitize


register = template.Library()


@register.filter
def marked(text: str) -> str:
    """Render markdown text.

    :param text: The markdown text to render.
    :returns: The rendered HTML, from the sanitized markdown text.
    """
    return mark_safe(markdown(sanitize(text)))
