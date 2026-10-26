"""Person name helpers."""

import re
import unicodedata


TITLES = frozenset(
    {
        "dr",
        "drs",
        "dokter",
        "docteur",
        "prof",
        "professor",
        "ir",
        "dhr",
        "mevr",
        "mevrouw",
        "mr",
        "mrs",
        "ms",
        "mme",
        "md",
        "phd",
        "huisarts",
        "tandarts",
    }
)
PARTICLES = frozenset(
    {
        "d",
        "da",
        "de",
        "del",
        "della",
        "den",
        "der",
        "des",
        "di",
        "du",
        "het",
        "la",
        "le",
        "t",
        "te",
        "ten",
        "ter",
        "van",
    }
)
# Letters that Unicode does not decompose into a base letter and an accent.
LETTERS = str.maketrans({"ø": "o", "ł": "l", "đ": "d", "ð": "d", "þ": "th", "æ": "ae", "œ": "oe", "ı": "i"})


def name_words(name: str) -> list[str]:
    """Return the words of a person's name, without case, accents, punctuation or titles.

    :param name: The name.
    :returns: The words of the name, in order.
    """
    plain = unicodedata.normalize("NFKD", name.casefold().translate(LETTERS))
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    return [word for word in re.findall(r"[^\W\d_]+", plain) if word not in TITLES]


def name_slug(name: str) -> str:
    """Return the ASCII words of a person's name, joined by dots as in an email address.

    :param name: The name.
    :returns: The slug, empty when the name has no ASCII letters.
    """
    words = (word.encode("ascii", "ignore").decode() for word in name_words(name))
    return ".".join(word for word in words if word)


def names_match(name: str, other: str, *, strict: bool = False) -> bool:
    """Tell whether two names can be the name of the same person, either way round.

    They can when they have the same words, ignoring case, accents, punctuation, word order and titles, or the same
    first word and the same letters ("Hélène Du Bois" and "Hélène Dubois"). Unless strict, it is also enough that each
    whole word of the shorter name is a word of the other one and each initial the initial of another one, as long as
    one of the whole words is not a particle: "Dr. Peeters" and "J. Peeters" match "Jan Peeters", "J. P." and "Jan De"
    do not match "Jan Peeters", and neither does "Jan Dewulf" match "Jan D. Peeters".

    :param name: A name.
    :param other: The other name.
    :param strict: Whether only names with the same words match.
    :returns: Whether the names match.
    """
    words, other_words = name_words(name), name_words(other)

    if not words or not other_words:
        return False

    if sorted(words) == sorted(other_words):
        return True

    if words[0] == other_words[0] and "".join(words) == "".join(other_words):
        return True

    if strict:
        return False

    if len(words) == len(other_words):
        return _fits(words, other_words) or _fits(other_words, words)

    return _fits(*sorted((words, other_words), key=len))


def _fits(shorter: list[str], longer: list[str]) -> bool:
    """Tell whether a name fits a longer one: its whole words are words of it, and its initials initials of others.

    :param shorter: The words of the name.
    :param longer: The words of the longer name.
    :returns: Whether it fits, with at least one whole word that is not a particle.
    """
    unmatched = list(longer)

    for word in sorted(shorter, key=len, reverse=True):  # whole words take their own word before initials take any
        match = next((w for w in unmatched if w == word or (len(word) == 1 and w[0] == word)), None)

        if match is None:
            return False

        unmatched.remove(match)

    return any(len(word) > 1 and word not in PARTICLES for word in shorter)
