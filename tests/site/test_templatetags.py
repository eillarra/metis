import pytest

from metis.site.templatetags.dict import dict_key
from metis.site.templatetags.markdown import marked


@pytest.mark.parametrize(
    "d, k, expected",
    [
        ({"a": 1, "b": 2}, "a", 1),
        ({"a": 1, "b": 2}, "b", 2),
        ({"a": 1, "b": 2}, "c", ""),
        ({}, "a", ""),
        ({"a": 1, "b": 2}, "", ""),
        ("Not a dict", "a", ""),
    ],
)
def test_dict(d, k, expected):  # noqa: D103
    assert dict_key(d, k) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("", ""),
        ("Hello", "<p>Hello</p>"),
        ("Hello\nWorld", "<p>Hello\nWorld</p>"),
        ("Hello\n\nWorld", "<p>Hello</p>\n<p>World</p>"),
        ("Hello\n\nWorld\n", "<p>Hello</p>\n<p>World</p>"),
        ("- Hello\n- World", "<ul>\n<li>Hello</li>\n<li>World</li>\n</ul>"),
    ],
)
def test_marked(text, expected):  # noqa: D103
    assert marked(text) == expected
