"""Tests for the person name helpers."""

import pytest

from metis.utils.names import name_slug, name_words, names_match


@pytest.mark.unit
def test_name_words():
    """Case, accents, punctuation and titles are left out, and letters that do not decompose are spelled out."""
    assert name_words(" Dr. Hélène  DU-BOIS, huisarts ") == ["helene", "du", "bois"]
    assert name_words("Søren Łukasz Øster") == ["soren", "lukasz", "oster"]
    assert name_words("Γιώργος Παπαδόπουλος") == ["γιωργοσ", "παπαδοπουλοσ"]  # casefolded: a final ς is a σ


@pytest.mark.unit
def test_name_slug():
    """The slug of a name has its ASCII words only."""
    assert name_slug("Dr. Marie-Claire Van den Broeck") == "marie.claire.van.den.broeck"
    assert name_slug("Γιώργος Παπαδόπουλος") == ""


@pytest.mark.unit
@pytest.mark.parametrize(
    ("name", "other"),
    [
        ("Jan Peeters", "Jan Peeters"),
        ("jan  peeters", "Jan Peeters"),
        ("Peeters Jan", "Jan Peeters"),
        ("Dr. Jan Peeters", "Jan Peeters"),
        ("Drs. Jan Peeters", "Jan Peeters"),
        ("Jan Peeters, huisarts", "Jan Peeters"),
        ("Helene Dubois", "Hélène Dubois"),
        ("Hélène Du Bois", "Hélène Dubois"),
        ("Marie-Claire Vandenbroeck", "Marie-Claire Van den Broeck"),
        ("Soren Kierkegaard", "Søren Kierkegaard"),
        ("ΓΙΏΡΓΟΣ Παπαδόπουλος", "Γιώργος Παπαδόπουλος"),
    ],
)
def test_names_match_same_words(name, other):
    """Names with the same words match, either way round, also when strict."""
    for first, second in [(name, other), (other, name)]:
        assert names_match(first, second)
        assert names_match(first, second, strict=True)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("name", "other"),
    [
        ("Dr. Peeters", "Jan Peeters"),
        ("J. Peeters", "Jan Peeters"),
        ("Dr. S. Maes", "Sofie Maes"),
        ("Marie Van den Broeck", "Marie-Claire Van den Broeck"),
        ("An De Smet-Claes", "An Claes"),
        ("J. Jan", "Jan Jo"),
    ],
)
def test_names_match_shorter_name(name, other):
    """A shorter name, or one with initials, matches either way round, unless strict."""
    for first, second in [(name, other), (other, name)]:
        assert names_match(first, second)
        assert not names_match(first, second, strict=True)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("name", "other"),
    [
        ("Marc Peeters", "Jan Peeters"),
        ("Sofie Mertens", "Sofie Maes"),
        ("S. Mertens", "Sofie Maes"),
        ("An De Smet", "An Claes"),
        ("Sofie Dewulf", "Sofie D. Maes"),
        ("De", "Lies de Smet"),
        ("Ann Ada", "Anna Da"),
        ("Huisartsenpraktijk Zuid", "Jan Peeters"),
        ("J. P.", "Jan Peeters"),
        ("Dr.", "Jan Peeters"),
        ("", "Jan Peeters"),
    ],
)
def test_names_do_not_match(name, other):
    """Another first name or surname, an initial for a surname, a particle, or nothing but initials does not match."""
    for first, second in [(name, other), (other, name)]:
        assert not names_match(first, second)
