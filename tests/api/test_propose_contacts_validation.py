"""Business rules of a student's place proposal.

A proposal never grants place-admin rights, never names a student of the project as mentor, only
accepts contacts who may mentor, links a user of a known address only under their own name, refuses
bad input with 400, and leaves nothing behind when refused.
"""

from http import HTTPStatus as status
from unittest.mock import patch

import pytest
from django.urls import reverse

from metis.models import Contact, Internship, Mentor, Place, ProjectPlace, User
from metis.models.rel.phone_numbers import PhoneNumber
from tests._factories import (
    ContactFactory,
    EducationFactory,
    InternshipFactory,
    PlaceFactory,
    StudentFactory,
    UserFactory,
)


PROPOSE_URL = "v1:student-preplanned-internship-list"
SEARCH_URL = "v1:student-preplanned-internship-search-places"


def _preplanning_internship(project) -> Internship:
    period = project.periods.first()
    return InternshipFactory.create(
        project=project,
        period=period,
        project_place=None,
        status=Internship.PREPLANNING,
        student=StudentFactory.create(project=project),
        discipline=period.program_internship.get_available_disciplines().first(),
    )


@pytest.fixture
def internship(db, t_project) -> Internship:  # noqa: D103
    return _preplanning_internship(t_project)


@pytest.fixture
def classmate(db, t_project) -> User:
    """A student of the same project."""
    return _preplanning_internship(t_project).student.user


@pytest.fixture
def place(db, t_project) -> Place:  # noqa: D103
    return PlaceFactory.create(education=t_project.education)


@pytest.fixture(autouse=True)
def as_student(api_client, internship) -> None:
    """Log in as the internship's student."""
    api_client.force_authenticate(user=internship.student.user)


def _propose(api_client, internship, **data):
    return api_client.post(reverse(PROPOSE_URL), {"internship_id": internship.id, **data}, format="json")


def _propose_new_mentor(api_client, internship, place, email, name="New Mentor", **data):
    """Scenario 2: existing place, mentor given by name and email."""
    return _propose(
        api_client,
        internship,
        place_id=place.id,
        place_contact_name=name,
        place_contact_email=email,
        **data,
    )


def _propose_by_name(api_client, internship, place_name, email, name="New Mentor", **data):
    """Scenario 3: place and mentor given by name, as the student UI does."""
    return _propose(
        api_client,
        internship,
        place_name=place_name,
        place_address="Somewhere 1, 9000 Gent",
        place_contact_name=name,
        place_contact_email=email,
        **data,
    )


@pytest.mark.api
class TestMentorNeverBecomesAdmin:
    """Regression: admin rights come from the education office, never from a student's proposal."""

    def test_new_mentor_at_existing_place(self, api_client, internship, place):
        """Scenario 2 links the new mentor as a plain mentor contact."""
        response = _propose_new_mentor(api_client, internship, place, "newmentor@place.com")
        assert response.status_code == status.CREATED

        contact = place.contacts.get(user__email="newmentor@place.com")
        assert contact.is_admin is False
        assert contact.is_mentor is True

    def test_new_mentor_at_place_found_by_name(self, api_client, internship, place):
        """Scenario 3 reusing an existing place (the UI path) links the new mentor as a plain mentor contact."""
        response = _propose_by_name(api_client, internship, place.name, "byname@place.com")
        assert response.status_code == status.CREATED

        contact = Contact.objects.get(user__email="byname@place.com")
        assert contact.place == place
        assert contact.is_admin is False

    def test_new_mentor_at_new_place(self, api_client, internship):
        """Scenario 3 creating a place links the new mentor as a plain mentor contact."""
        response = _propose_by_name(api_client, internship, "Brand New Practice", "brandnew@place.com")
        assert response.status_code == status.CREATED

        contact = Contact.objects.get(user__email="brandnew@place.com")
        assert contact.place.name == "Brand New Practice"
        assert contact.is_admin is False

    def test_existing_contact_keeps_flags(self, api_client, internship, place):
        """Naming an existing non-admin contact neither fails on the unique (place, user) pair nor promotes them."""
        contact = ContactFactory.create(place=place, is_admin=False, is_mentor=True)

        response = _propose_new_mentor(api_client, internship, place, contact.user.email, contact.user.get_full_name())
        assert response.status_code == status.CREATED

        contact.refresh_from_db()
        assert contact.is_admin is False
        assert internship.mentors.filter(user=contact.user, is_primary=True).exists()

    def test_existing_admin_keeps_flags(self, api_client, internship, place):
        """Naming an existing admin contact (found by place name and email) does not revoke their admin rights."""
        admin = ContactFactory.create(place=place, is_admin=True, is_mentor=True)

        response = _propose_by_name(api_client, internship, place.name, admin.user.email, admin.user.get_full_name())
        assert response.status_code == status.CREATED

        admin.refresh_from_db()
        assert admin.is_admin is True
        assert internship.mentors.filter(user=admin.user).exists()


@pytest.mark.api
class TestMentorRules:
    """Who may be named as mentor."""

    def test_existing_non_primary_mentor_is_promoted(self, api_client, internship, place):
        """An existing non-primary mentor is promoted instead of crashing on the unique (internship, user) pair."""
        contact = ContactFactory.create(place=place, is_mentor=True)
        Mentor.objects.create(internship=internship, user=contact.user, is_primary=False)

        response = _propose(api_client, internship, place_id=place.id, mentor_id=contact.id)
        assert response.status_code == status.CREATED
        assert internship.mentors.get(user=contact.user).is_primary is True

    def test_existing_place_and_mentor(self, api_client, internship, place):
        """Scenario 1 assigns the place and makes the chosen contact the primary mentor."""
        contact = ContactFactory.create(place=place, is_mentor=True)

        response = _propose(api_client, internship, place_id=place.id, mentor_id=contact.id)
        assert response.status_code == status.CREATED
        internship.refresh_from_db()
        assert internship.project_place.place == place
        assert internship.mentors.get(user=contact.user).is_primary is True

    def test_mentor_name_in_another_script(self, api_client, internship, place):
        """A name of one-character words in a script without ASCII letters is a name all the same."""
        response = _propose_new_mentor(api_client, internship, place, "cjk@place.example", "李 伟")

        assert response.status_code == status.CREATED
        user = internship.mentors.get().user
        assert (user.first_name, user.last_name) == ("李", "伟")

    def test_place_of_another_education_cannot_be_selected(self, api_client, internship):
        """A place (and its contact) of another education is refused."""
        other_place = PlaceFactory.create(
            education=EducationFactory.create(faculty=internship.project.education.faculty)
        )
        contact = ContactFactory.create(place=other_place, is_mentor=True)

        response = _propose(api_client, internship, place_id=other_place.id, mentor_id=contact.id)
        assert response.status_code == status.BAD_REQUEST
        assert response.data == {"detail": "Invalid place or mentor selection"}

    def test_contact_of_another_place_cannot_be_selected(self, api_client, internship, place):
        """A mentor id must belong to the chosen place."""
        contact = ContactFactory.create(place=PlaceFactory.create(education=place.education), is_mentor=True)

        response = _propose(api_client, internship, place_id=place.id, mentor_id=contact.id)
        assert response.status_code == status.BAD_REQUEST
        assert response.data == {"detail": "Invalid place or mentor selection"}

    @pytest.mark.parametrize(
        ("address", "own_name"),
        [
            ("{local}@{domain}", True),
            ("{local}@{domain}", False),
            ("{local}+stage@{domain}", False),
            ("{LOCAL}++x@{domain}", False),
        ],
    )
    def test_student_cannot_mentor_themselves(self, api_client, internship, place, address, own_name):
        """The student can't name themselves (mentors evaluate and approve timesheets), not even under another name.

        At their address, a `+tag` or an alias of it, the mentor's emails would reach the student under any name.
        """
        student_user = internship.student.user
        local, domain = student_user.email.split("@")
        email = address.format(local=local, LOCAL=local.upper(), domain=domain)
        name = student_user.get_full_name() if own_name else "New Mentor"
        contacts, users = place.contacts.count(), User.objects.count()

        response = _propose_new_mentor(api_client, internship, place, email, name)
        assert response.status_code == status.BAD_REQUEST
        assert response.data == {"detail": "A student of this project cannot be a mentor."}
        assert not internship.mentors.exists()
        assert (place.contacts.count(), User.objects.count()) == (contacts, users)

    def test_classmate_cannot_be_named_by_email(self, api_client, internship, classmate, place):
        """A student of the same project can't be named by email, under any name."""
        response = _propose_new_mentor(api_client, internship, place, classmate.email)
        assert response.status_code == status.BAD_REQUEST
        assert "cannot be a mentor" in str(response.data["detail"])
        assert not internship.mentors.exists()
        assert not place.contacts.filter(user=classmate).exists()

    def test_contact_sharing_a_classmates_mailbox_cannot_be_selected(self, api_client, internship, classmate, place):
        """A contact who uses a classmate's mailbox can't be selected by id either: the classmate gets their emails."""
        local, domain = classmate.email.split("@")
        contact = ContactFactory.create(place=place, user=UserFactory(email=f"{local}++colleague@{domain}"))

        response = _propose(api_client, internship, place_id=place.id, mentor_id=contact.id)
        assert response.status_code == status.BAD_REQUEST
        assert response.data == {"detail": "A student of this project cannot be a mentor."}
        assert not internship.mentors.exists()

    def test_classmate_cannot_be_selected(self, api_client, internship, classmate, place):
        """A student of the same project can't be selected, even when they are a mentor contact of the place."""
        contact = ContactFactory.create(place=place, user=classmate, is_mentor=True)

        response = _propose(api_client, internship, place_id=place.id, mentor_id=contact.id)
        assert response.status_code == status.BAD_REQUEST
        assert "cannot be a mentor" in str(response.data["detail"])
        assert not internship.mentors.exists()

    def test_non_mentor_contact_cannot_be_selected(self, api_client, internship, place):
        """A contact without mentor rights can't be selected by id."""
        contact = ContactFactory.create(place=place, is_mentor=False)

        response = _propose(api_client, internship, place_id=place.id, mentor_id=contact.id)
        assert response.status_code == status.BAD_REQUEST
        assert response.data == {"detail": "Invalid place or mentor selection"}
        assert not internship.mentors.exists()

    def test_non_mentor_contact_cannot_be_named(self, api_client, internship, place):
        """A contact without mentor rights can't be named by their name and email address either."""
        contact = ContactFactory.create(place=place, is_mentor=False)

        response = _propose_new_mentor(api_client, internship, place, contact.user.email, contact.user.get_full_name())
        assert response.status_code == status.BAD_REQUEST
        assert response.data == {"detail": "This contact cannot be a mentor for this place."}
        assert not internship.mentors.exists()


@pytest.mark.api
class TestMentorAtAKnownAddress:
    """A mentor named at an address that is in use is the user of that mailbox with the name, or someone new."""

    @pytest.mark.parametrize("by_place_name", [False, True])
    def test_other_person_gets_an_alias(
        self, api_client, internship, place, by_place_name, django_capture_on_commit_callbacks
    ):
        """Someone else at a contact's address gets a user with an alias of it, not registered at UGent."""
        contact = ContactFactory.create(place=place, is_mentor=True)
        mailbox, domain = contact.user.email.split("@")

        with (
            patch("metis.models.users.register_emails_at_ugent") as mock_register,
            django_capture_on_commit_callbacks(execute=True),
        ):
            if by_place_name:
                response = _propose_by_name(api_client, internship, place.name, contact.user.email, "Sofie Maes")
            else:
                response = _propose_new_mentor(api_client, internship, place, contact.user.email, "Sofie Maes")

        assert response.status_code == status.CREATED
        mentor = internship.mentors.get().user
        assert mentor != contact.user
        assert mentor.email == f"{mailbox}++sofie.maes@{domain}"
        assert place.contacts.filter(user=mentor, is_admin=False).exists()
        mock_register.assert_not_called()

    def test_other_person_at_a_non_mentor_contacts_address_gets_an_alias(self, api_client, internship, place):
        """Another name at the address of a contact without mentor rights is someone else, who gets an alias."""
        contact = ContactFactory.create(place=place, is_mentor=False)

        response = _propose_new_mentor(api_client, internship, place, contact.user.email, "Sofie Maes")

        assert response.status_code == status.CREATED
        assert internship.mentors.get().user.email == contact.user.email.replace("@", "++sofie.maes@")
        assert not place.contacts.get(user=contact.user).is_mentor

    def test_person_behind_a_shared_mailbox(self, api_client, internship, place):
        """The user of an alias is found by the address of the mailbox and the name."""
        UserFactory(first_name="Jan", last_name="Peeters", email="info@praktijk.example")
        tom = UserFactory(first_name="Tom", last_name="Verhoeven", email="info++tom@praktijk.example")
        users = User.objects.count()

        response = _propose_new_mentor(api_client, internship, place, "INFO@praktijk.example", "Dr. Tom Verhoeven")

        assert response.status_code == status.CREATED
        assert internship.mentors.get().user == tom
        assert User.objects.count() == users

    def test_name_of_several_people_is_refused(self, api_client, internship, place):
        """Nobody is guessed when several users of the mailbox have the name."""
        UserFactory(first_name="Jan", last_name="Peeters", email="info++jan@praktijk.example")
        UserFactory(first_name="Jan", last_name="Peeters", email="info++jan.sr@praktijk.example")

        response = _propose_new_mentor(api_client, internship, place, "info@praktijk.example", "Jan Peeters")

        assert response.status_code == status.BAD_REQUEST
        assert response.data == {
            "detail": "Several people with this name use this email address: ask the education office."
        }
        assert not internship.mentors.exists()


@pytest.mark.api
class TestRefusedProposalLeavesNothing:
    """A refused proposal creates no records and registers nothing at UGent."""

    def test_refused_proposal_rolls_back_new_place(self, api_client, internship, classmate):
        """A refusal after the place was created rolls the place back."""
        response = _propose_by_name(api_client, internship, "Rolled Back Practice", classmate.email)
        assert response.status_code == status.BAD_REQUEST
        assert not Place.objects.filter(name="Rolled Back Practice").exists()

    def test_invalid_phone_creates_nothing(self, api_client, internship, place, django_capture_on_commit_callbacks):
        """An invalid phone number is refused before any user is created or registered at UGent."""
        with (
            patch("metis.models.users.register_emails_at_ugent") as mock_register,
            django_capture_on_commit_callbacks(execute=True) as callbacks,
        ):
            response = _propose_new_mentor(
                api_client, internship, place, "phoneless@place.com", place_contact_phone_number="not a number"
            )

        assert response.status_code == status.BAD_REQUEST
        assert response.data == {"detail": "Invalid phone number"}
        assert callbacks == []
        mock_register.assert_not_called()
        assert not User.objects.filter(email="phoneless@place.com").exists()
        assert not internship.mentors.exists()

    def test_failure_after_user_creation_rolls_everything_back(
        self, api_client, internship, place, django_capture_on_commit_callbacks
    ):
        """A crash late in the request removes the new user and contact, and never registers them at UGent."""
        with (
            patch("metis.models.users.register_emails_at_ugent") as mock_register,
            patch.object(ProjectPlace.objects, "get_or_create", side_effect=RuntimeError("boom")),
            django_capture_on_commit_callbacks(execute=True) as callbacks,
            pytest.raises(RuntimeError),
        ):
            _propose_new_mentor(api_client, internship, place, "crash@place.com")

        assert callbacks == []
        mock_register.assert_not_called()
        assert not User.objects.filter(email="crash@place.com").exists()
        assert not place.contacts.filter(user__email="crash@place.com").exists()

    def test_new_mentor_is_registered_at_ugent_after_commit(
        self, api_client, internship, place, django_capture_on_commit_callbacks
    ):
        """A successful proposal registers the new mentor's address once, when the request has committed."""
        with patch("metis.models.users.register_emails_at_ugent") as mock_register:
            with django_capture_on_commit_callbacks(execute=True):
                response = _propose_new_mentor(api_client, internship, place, "register@place.com")
                mock_register.assert_not_called()

            assert response.status_code == status.CREATED
            mock_register.assert_called_once_with(["register@place.com"])

    def test_concurrently_created_place_is_reused(self, api_client, internship):
        """Losing the race to create the same place reuses the winner's place."""
        winner = PlaceFactory.create(education=internship.project.education, name="Racy Practice", code="Racy Practice")

        with (
            patch("metis.api.views.user.student.find_similar_places", return_value=[]),
            patch("metis.api.views.user.student.find_place_by_name_fuzzy", return_value=None),
        ):
            response = _propose_by_name(api_client, internship, "Racy Practice", "racy@place.com")

        assert response.status_code == status.CREATED
        assert Place.objects.filter(education=winner.education, code="Racy Practice").count() == 1
        assert winner.contacts.filter(user__email="racy@place.com").exists()

    def test_duplicate_phone_is_ignored(self, api_client, internship, place):
        """A phone number the place already has is skipped instead of failing the proposal."""
        PhoneNumber.objects.create(content_object=place, number="+32 987654321", type=PhoneNumber.MOBILE)

        response = _propose_new_mentor(
            api_client, internship, place, "samephone@place.com", place_contact_phone_number="+32 987654321"
        )
        assert response.status_code == status.CREATED
        assert place.phone_numbers.count() == 1

    def test_duplicate_phone_of_new_place_flow_is_ignored(self, api_client, internship, place):
        """The same holds when the place is found by name (landline path)."""
        PhoneNumber.objects.create(content_object=place, number="+32 987654321", type=PhoneNumber.LANDLINE)

        response = _propose_by_name(
            api_client, internship, place.name, "samephone2@place.com", place_contact_phone_number="+32 987654321"
        )
        assert response.status_code == status.CREATED
        assert Contact.objects.get(user__email="samephone2@place.com").place == place
        assert place.phone_numbers.count() == 1

    def test_new_phone_is_added(self, api_client, internship, place):
        """A new phone number is added to the place."""
        response = _propose_new_mentor(
            api_client, internship, place, "newphone@place.com", place_contact_phone_number="0498 12 34 56"
        )
        assert response.status_code == status.CREATED
        assert place.phone_numbers.filter(type=PhoneNumber.MOBILE).count() == 1


@pytest.mark.api
class TestInvalidInput:
    """Malformed input answers 400 in the ``{"detail": "..."}`` shape, never 500."""

    @pytest.mark.parametrize("name", ["   ", 123, None])
    def test_missing_mentor_name(self, api_client, internship, place, name):
        """A blank or non-text mentor name is refused."""
        response = _propose(
            api_client,
            internship,
            place_id=place.id,
            place_contact_name=name,
            place_contact_email="noname@place.com",
        )
        assert response.status_code == status.BAD_REQUEST
        assert response.data == {"detail": "A name is required for the mentor."}

    @pytest.mark.parametrize("name", ["Dr.", "J. P.", "---"])
    def test_mentor_name_without_a_word(self, api_client, internship, place, name):
        """A mentor name of a title, punctuation or initials only is refused as such."""
        response = _propose(
            api_client,
            internship,
            place_id=place.id,
            place_contact_name=name,
            place_contact_email="noname@place.com",
        )
        assert response.status_code == status.BAD_REQUEST
        assert response.data == {"detail": "A name with more than an initial is required for the mentor."}

    @pytest.mark.parametrize("value", ["abc", True, 1.9, -1, 0, "²"])
    def test_invalid_id(self, api_client, internship, place, value):
        """An id that is not a whole number above zero is refused."""
        response = _propose(api_client, internship, place_id=value, mentor_id=1)
        assert response.status_code == status.BAD_REQUEST
        assert response.data == {"detail": f"Invalid id: {value!r}."}

    def test_missing_internship_id(self, api_client, internship):
        """A proposal without internship is refused as invalid, not as forbidden."""
        response = api_client.post(reverse(PROPOSE_URL), {}, format="json")
        assert response.status_code == status.BAD_REQUEST
        assert response.data == {"detail": "Missing required field: internship_id"}

    @pytest.mark.parametrize("phone", [12345, ["+32 987654321"]])
    def test_non_text_phone(self, api_client, internship, place, phone):
        """A phone number that is not text is refused."""
        response = _propose_new_mentor(
            api_client, internship, place, "phone@place.com", place_contact_phone_number=phone
        )
        assert response.status_code == status.BAD_REQUEST
        assert response.data == {"detail": "Invalid phone number"}

    def test_too_long_mentor_name(self, api_client, internship, place):
        """A mentor name that doesn't fit in a user is refused."""
        response = _propose_new_mentor(api_client, internship, place, "long@place.example", f"Jan {'P' * 147}")
        assert response.status_code == status.BAD_REQUEST
        assert response.data == {"detail": "The name of the mentor is too long."}
        assert not User.objects.filter(email="long@place.example").exists()

    @pytest.mark.parametrize("by_place_name", [False, True])
    @pytest.mark.parametrize("email", [12345, ["a@place.example"], "", "not-an-email", "++tom@place.example", None])
    def test_invalid_email(self, api_client, internship, place, by_place_name, email):
        """A mentor email that is missing, not text, malformed or without a mailbox is refused the same way."""
        if by_place_name:
            response = _propose_by_name(api_client, internship, place.name, email)
        else:
            response = _propose_new_mentor(api_client, internship, place, email)

        assert response.status_code == status.BAD_REQUEST
        assert response.data == {"detail": "A valid email address is required for the mentor."}
        assert not internship.mentors.exists()

    def test_form_payload_without_address_and_phone(self, api_client, internship):
        """The student form leaves the optional address and phone number empty."""
        response = _propose(
            api_client,
            internship,
            place_name="Praktijk Form",
            place_address="",
            place_contact_name="New Mentor",
            place_contact_email="form@place.com",
            place_contact_phone_number="",
        )
        assert response.status_code == status.CREATED
        assert Contact.objects.filter(user__email="form@place.com", place__name="Praktijk Form").exists()

    def test_missing_new_place_field(self, api_client, internship):
        """Every field of a new place and mentor is required."""
        response = _propose(api_client, internship, place_name="Incomplete", place_address="Somewhere 1")
        assert response.status_code == status.BAD_REQUEST
        assert response.data == {"detail": "Field 'place_contact_name' is required for new place and mentor."}


@pytest.mark.api
class TestSearchPlaces:
    """Place search only covers the student's own educations and offers only contacts who may mentor."""

    def test_only_own_education(self, api_client, internship):
        """A place of the student's education is found; one of another education is not, whatever code is passed."""
        own = PlaceFactory.create(education=internship.project.education, name="Zebracentrum Gent")
        other_education = EducationFactory.create(faculty=internship.project.education.faculty)
        PlaceFactory.create(education=other_education, name="Zebracentrum Elders")
        url = reverse(SEARCH_URL)

        response = api_client.get(url, {"q": "Zebracentrum", "education": internship.project.education.code})
        assert [result["id"] for result in response.data["results"]] == [own.id]

        response = api_client.get(url, {"q": "Zebracentrum", "education": other_education.code})
        assert response.status_code == status.OK
        assert response.data["results"] == []

        response = api_client.get(url, {"q": "Zebracentrum", "education": "does-not-exist"})
        assert response.status_code == status.OK
        assert response.data["results"] == []

    def test_only_mentor_contacts(self, api_client, internship):
        """Contacts without mentor rights are not offered, and admin flags are not exposed."""
        place = PlaceFactory.create(education=internship.project.education, name="Zebracentrum Gent")
        mentor = ContactFactory.create(place=place, is_mentor=True)
        ContactFactory.create(place=place, is_mentor=False, is_admin=True)

        response = api_client.get(reverse(SEARCH_URL), {"q": "Zebracentrum"})
        [result] = response.data["results"]
        assert [offered["id"] for offered in result["mentors"]] == [mentor.id]
        assert "is_admin" not in result["mentors"][0]

    def test_hidden_contacts_cannot_be_probed(self, api_client, internship):
        """A place is not found through the name or email of a contact who is not offered as mentor."""
        place = PlaceFactory.create(education=internship.project.education, name="Zebracentrum Gent")
        hidden = ContactFactory.create(
            place=place, is_mentor=False, is_admin=True, user__first_name="Hidda", user__last_name="Hiddenson"
        )
        shown = ContactFactory.create(
            place=place, is_mentor=True, user__first_name="Shona", user__last_name="Shownberg"
        )
        url = reverse(SEARCH_URL)

        multi_part = ContactFactory.create(
            place=PlaceFactory.create(education=place.education, name="Zebracentrum Brugge"),
            is_mentor=False,
            user__first_name="Hildo",
            user__last_name="van den Bergh",
        )

        # The three-part name only matches through the "last word" variant of the name search.
        response = api_client.get(url, {"q": multi_part.user.name})
        assert response.data["results"] == []

        for term in (hidden.user.email, hidden.user.last_name, hidden.user.name):
            response = api_client.get(url, {"q": term})
            assert response.status_code == status.OK
            assert response.data["results"] == [], term

        response = api_client.get(url, {"q": shown.user.email})
        assert [result["id"] for result in response.data["results"]] == [place.id]
