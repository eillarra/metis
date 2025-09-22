"""Utilities for place management and duplicate detection."""

import difflib
import re
from typing import TYPE_CHECKING

from django.db.models import Q


if TYPE_CHECKING:
    from metis.models import Place
    from metis.models.educations import Education
else:
    from metis.models import Place

if TYPE_CHECKING:
    from metis.models.educations import Education


def normalize_place_name(name: str) -> str:
    """Normalize a place name for comparison.

    :param name: The place name to normalize.
    :returns: The normalized place name.
    """
    if not name:
        return ""

    # Convert to lowercase and strip whitespace
    normalized = name.lower().strip()

    # Remove common prefixes and suffixes
    prefixes_to_remove = [
        r"^(huis)?artsen?praktijk\s+",
        r"^dokters?praktijk\s+",
        r"^praktijk\s+",
        r"^de\s+praktijk\s+",
        r"^medisch\s+centrum\s+",
        r"^artsen?centrum\s+",
    ]

    for prefix in prefixes_to_remove:
        normalized = re.sub(prefix, "", normalized, flags=re.IGNORECASE)

    # Normalize whitespace and punctuation
    normalized = re.sub(r"[^\w\s]", " ", normalized)  # Replace punctuation with spaces
    normalized = re.sub(r"\s+", " ", normalized)  # Collapse multiple spaces

    return normalized.strip()


def normalize_address(address: str) -> str:
    """Normalize an address for comparison.

    :param address: The address to normalize.
    :returns: The normalized address.
    """
    if not address:
        return ""

    normalized = address.lower().strip()

    # Remove common variations
    normalized = re.sub(r"[^\w\s]", " ", normalized)  # Replace punctuation with spaces
    normalized = re.sub(r"\s+", " ", normalized)  # Collapse multiple spaces
    normalized = re.sub(r"\bbv?\b", "", normalized)  # Remove "b" or "bv" (bus)
    normalized = re.sub(r"\bstraat\b", "str", normalized)  # Normalize street
    normalized = re.sub(r"\blaan\b", "ln", normalized)  # Normalize lane

    return normalized.strip()


def find_similar_places(
    place_name: str,
    address: str,
    contact_email: str,
    education: "Education",
    name_threshold: float = 0.8,
    address_threshold: float = 0.9,
) -> list[Place]:
    """Find places that might be duplicates based on name, address, and contact similarity.

    :param place_name: The name of the place to search for.
    :param address: The address to compare against.
    :param contact_email: The contact email to compare against.
    :param education: The education to search within.
    :param name_threshold: Similarity threshold for name matching (0.0 to 1.0).
    :param address_threshold: Similarity threshold for address matching (0.0 to 1.0).
    :returns: List of potentially duplicate places.
    """
    similar_places = []
    normalized_name = normalize_place_name(place_name)
    normalized_address = normalize_address(address)

    # Get all places for this education with related data
    places = Place.objects.filter(education=education).prefetch_related("addresses", "contacts__user__emailaddress_set")

    for place in places:
        similarity_score = 0
        reasons = []

        # Check name similarity
        place_normalized_name = normalize_place_name(place.name)
        if place_normalized_name and normalized_name:
            name_similarity = difflib.SequenceMatcher(None, normalized_name, place_normalized_name).ratio()
            if name_similarity >= name_threshold:
                similarity_score += name_similarity * 0.4  # 40% weight
                reasons.append(f"name_similarity_{name_similarity:.2f}")

        # Check address similarity
        if normalized_address:
            for addr in place.addresses.all():
                addr_normalized = normalize_address(addr.full_address)
                if addr_normalized:
                    address_similarity = difflib.SequenceMatcher(None, normalized_address, addr_normalized).ratio()
                    if address_similarity >= address_threshold:
                        similarity_score += address_similarity * 0.5  # 50% weight
                        reasons.append(f"address_similarity_{address_similarity:.2f}")
                        break

        # Check email similarity (exact match for emails)
        if contact_email:
            for contact in place.contacts.all():  # type: ignore[attr-defined]
                for email_addr in contact.user.emailaddress_set.all():
                    if email_addr.email.lower() == contact_email.lower():
                        similarity_score += 0.3  # 30% weight
                        reasons.append("email_match")
                        break

        # If we found significant similarity, add to results
        if similarity_score > 0.5:  # Minimum 50% similarity
            similar_places.append((place, similarity_score, reasons))

    # Sort by similarity score (highest first) and extract places
    similar_places.sort(key=lambda item: item[1], reverse=True)

    return [item[0] for item in similar_places]


def find_place_by_name_fuzzy(name: str, education: "Education") -> Place | None:
    """Enhanced version of find_place_by_name with fuzzy matching.

    :param name: The place name to search for.
    :param education: The education to search within.
    :returns: The most similar place or None if no good match found.
    """
    # First try exact match (backwards compatibility)
    try:
        return Place.objects.get(name=name, education=education)
    except Place.DoesNotExist:
        pass

    # Try fuzzy matching
    similar_places = find_similar_places(
        place_name=name,
        address="",
        contact_email="",
        education=education,
        name_threshold=0.9,  # High threshold for name-only matching
    )

    return similar_places[0] if similar_places else None


def search_places_for_student(query: str, education: "Education", limit: int = 10) -> list[dict]:
    """Search places that students can select from.

    :param query: The search query.
    :param education: The education to search within.
    :param limit: Maximum number of results to return.
    :returns: List of place data suitable for frontend autocomplete.
    """
    if not query or len(query) < 2:
        return []

    # Normalize and create search variations
    normalized_query = re.sub(r"\s+", " ", query.strip().lower())
    search_terms = [
        query,  # Original query
        normalized_query,  # Normalized spaces
        normalized_query.replace(" ", ""),  # No spaces version
        " ".join(normalized_query.split()),  # Clean spacing
    ]

    # Remove duplicates while preserving order
    unique_terms = []
    for term in search_terms:
        if term and term not in unique_terms:
            unique_terms.append(term)

    # Build comprehensive search conditions for all variations
    all_conditions = Q()

    for term in unique_terms:
        term_conditions = (
            Q(name__icontains=term)
            | Q(code__icontains=term)
            | Q(contacts__user__first_name__icontains=term)
            | Q(contacts__user__last_name__icontains=term)
            | Q(contacts__user__email__icontains=term)
        )
        all_conditions |= term_conditions

    # Build full name search conditions separately to avoid JOIN issues
    full_name_conditions = Q()
    for term in unique_terms:
        term_lower = term.lower()
        term_parts = term_lower.split()

        if len(term_parts) >= 2:
            # For multi-word terms like "pauline de wispelaere"
            first_name = term_parts[0]
            last_name_parts = term_parts[1:]

            # Try different combinations of the name parts
            full_name_conditions |= Q(contacts__user__first_name__icontains=first_name) & Q(
                contacts__user__last_name__icontains=" ".join(last_name_parts)
            )

            # Also try with the last word only (in case middle names/particles)
            if len(last_name_parts) > 1:
                full_name_conditions |= Q(contacts__user__first_name__icontains=first_name) & Q(
                    contacts__user__last_name__icontains=last_name_parts[-1]
                )

        # Also try without spaces for names like "paulinedewispelaere"
        if len(term_lower) > 6 and " " not in term_lower:  # Only for reasonable length terms without spaces
            # Try different split points to find first+last name combinations
            for split_point in range(4, len(term_lower) - 3):  # At least 4 chars for first, 3 for last
                possible_first = term_lower[:split_point]
                possible_last = term_lower[split_point:]

                full_name_conditions |= Q(contacts__user__first_name__icontains=possible_first) & Q(
                    contacts__user__last_name__icontains=possible_last
                )

    # Get unique place IDs first to avoid duplicates
    place_ids = set()

    # Search by basic place info
    basic_places = (
        Place.objects.filter(education=education).filter(all_conditions).values_list("id", flat=True)[: limit * 2]
    )
    place_ids.update(basic_places)

    # Search by full name variations if we have multiple terms
    if len(unique_terms) > 0 and any(" " in term for term in unique_terms):
        name_places = (
            Place.objects.filter(education=education)
            .filter(full_name_conditions)
            .values_list("id", flat=True)[: limit * 2]
        )
        place_ids.update(name_places)

    # Now get the actual places with proper prefetch
    final_places = Place.objects.filter(id__in=list(place_ids)).prefetch_related("addresses", "contacts__user")[:limit]

    results = []
    for place in final_places:
        # Get primary address
        primary_address = place.addresses.first()

        # Get all contacts/mentors for this place
        all_contacts = place.contacts.all()  # type: ignore[attr-defined]
        mentors = []
        primary_contact = None

        for contact in all_contacts:
            mentor_info = {
                "id": contact.id,  # type: ignore[attr-defined]
                "name": contact.user.name,
                "email": contact.user.email,
                "is_admin": contact.is_admin,
            }
            mentors.append(mentor_info)

            # Set primary contact (prefer admin, then first)
            if primary_contact is None or (contact.is_admin and not primary_contact["is_admin"]):
                primary_contact = mentor_info

        results.append(
            {
                "id": place.id,  # type: ignore[attr-defined]
                "name": place.name,
                "address": primary_address.full_address if primary_address else "",
                # Backward compatibility - primary contact
                "contact_name": primary_contact["name"] if primary_contact else "",
                "contact_email": primary_contact["email"] if primary_contact else "",
                # New - all mentors available
                "mentors": mentors,
                "mentor_count": len(mentors),
            }
        )

    return results
