from http import HTTPStatus as status

import pytest
from django.urls import reverse

from metis.utils.factories import (
    CertificateDataFactory,
    ContactFactory,
    InternshipFactory,
    MentorFactory,
    StudentFactory,
)


@pytest.fixture
def internship(db, t_project):
    """Return an Internship instance."""
    student = StudentFactory.create(project=t_project)
    period = t_project.periods.first()
    project_place = t_project.place_set.first()
    available_disciplines = period.program_internship.get_available_disciplines()
    internship = InternshipFactory.create(
        project=t_project,
        period=period,
        project_place=project_place,
        student=student,
        discipline=available_disciplines.first(),
    )

    # save certificate items in period config
    period.config = {
        "certificate_items": [
            {"code": "item1", "label": {"en": "Item 1", "nl": "Item 1"}},
            {"code": "item2", "label": {"en": "Item 2", "nl": "Item 2"}},
        ]
    }
    period.save()

    MentorFactory.create(internship=internship)
    return internship


@pytest.fixture
def place_admin(db, internship):
    """Return a User instance that is a place admin."""
    admin = ContactFactory.create(place=internship.place, is_admin=True)
    return admin.user


@pytest.mark.api
class TestForAnonymous:
    """Tests for anonymous users."""

    expected_status_codes: dict[str, status] = {
        "certificate_list": status.FORBIDDEN,
        "certificate_create": status.FORBIDDEN,
        "certificate_update": status.FORBIDDEN,
        "certificate_delete": status.FORBIDDEN,
        "certificate_approve": status.FORBIDDEN,
    }

    def test_list_certificate_data(self, api_client, t_education, internship):  # noqa: D102
        url = reverse(
            "v1:project-internship-certificate-list", args=[t_education.id, internship.project_id, internship.id]
        )
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["certificate_list"]

    def test_create_certificate_data(self, api_client, t_education, internship):  # noqa: D102
        url = reverse(
            "v1:project-internship-certificate-list", args=[t_education.id, internship.project_id, internship.id]
        )
        response = api_client.post(url, {"data": {"item1": "01:00", "item2": "02:00"}})
        assert response.status_code == self.expected_status_codes["certificate_create"]

        if response.status_code == status.CREATED:
            assert response.data["internship"] == internship.id
            assert response.data["data"] == {"item1": "01:00", "item2": "02:00"}

    def test_approve_certificate_data(self, api_client, t_education, internship):  # noqa: D102
        certificate_data = CertificateDataFactory.create(
            internship=internship, data={"item1": "01:00", "item2": "02:00"}
        )
        url = reverse(
            "v1:project-internship-certificate-approve",
            args=[t_education.id, internship.project_id, internship.id, certificate_data.id],
        )
        response = api_client.post(url, {"signed_text": "signature"})
        assert response.status_code == self.expected_status_codes["certificate_approve"]

        if response.status_code == status.NO_CONTENT:
            assert internship.certificate_data.signatures.first().signed_text == "signature"


class TestForAuthenticated(TestForAnonymous):
    """Tests for authenticated users."""

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_random_user):  # noqa: D102
        api_client.force_authenticate(user=t_random_user)


class TestForMentor(TestForAuthenticated):
    """Tests for mentors."""

    expected_status_codes = {
        "certificate_list": status.FORBIDDEN,
        "certificate_create": status.FORBIDDEN,
        "certificate_update": status.FORBIDDEN,
        "certificate_delete": status.FORBIDDEN,
        "certificate_approve": status.FORBIDDEN,
    }

    @pytest.fixture(autouse=True)
    def setup(self, api_client, internship):  # noqa: D102
        api_client.force_authenticate(user=internship.mentors.first().user)


class TestForPlaceAdmin(TestForMentor):
    """Tests for place admins."""

    @pytest.fixture(autouse=True)
    def setup(self, api_client, place_admin):  # noqa: D102
        api_client.force_authenticate(user=place_admin)


class TestForStudent(TestForAuthenticated):
    """Tests for students."""

    expected_status_codes = {
        "certificate_list": status.OK,
        "certificate_create": status.CREATED,
        "certificate_update": status.FORBIDDEN,
        "certificate_update_with_reapproval": status.OK,
        "certificate_delete": status.NO_CONTENT,
        "certificate_approve": status.FORBIDDEN,
    }

    @pytest.fixture(autouse=True)
    def setup(self, api_client, internship):  # noqa: D102
        api_client.force_authenticate(user=internship.student.user)

    def _update_approved_certificate_data(self, api_client, t_education, internship, data, status_code):
        self.test_create_certificate_data(api_client, t_education, internship)
        internship.certificate_data.is_approved = True
        internship.certificate_data.save()

        url = reverse(
            "v1:project-internship-certificate-detail",
            args=[t_education.id, internship.project_id, internship.id, internship.certificate_data.id],
        )
        response = api_client.put(url, data)
        assert response.status_code == status_code

    def test_update_approved_certificate_data(self, api_client, t_education, internship):  # noqa: D102
        self._update_approved_certificate_data(
            api_client,
            t_education,
            internship,
            {"data": {"item1": "01:00", "item2": "02:00"}},
            self.expected_status_codes["certificate_update"],
        )

    def test_update_approved_certificate_with_reapproval(self, api_client, t_education, internship):  # noqa: D102
        self._update_approved_certificate_data(
            api_client,
            t_education,
            internship,
            {"__reapprove": True, "data": {"item1": "01:00", "item2": "02:00"}},
            self.expected_status_codes["certificate_update_with_reapproval"],
        )


class TestForOtherEducationOfficeMember(TestForAuthenticated):
    """Tests for office members of other educations."""

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_random_office_member):  # noqa: D102
        api_client.force_authenticate(user=t_random_office_member)


class TestForOfficeMember(TestForAuthenticated):
    """Tests for office members of the internship's education."""

    expected_status_codes = {
        "certificate_list": status.OK,
        "certificate_create": status.FORBIDDEN,
        "certificate_update": status.FORBIDDEN,
        "certificate_delete": status.FORBIDDEN,
        "certificate_approve": status.NO_CONTENT,
    }

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_office_member):  # noqa: D102
        api_client.force_authenticate(user=t_office_member)


class TestForProjectSupervisor(TestForAuthenticated):
    """Tests for a project supervisor."""

    expected_status_codes = {
        "certificate_list": status.OK,
        "certificate_create": status.FORBIDDEN,
        "certificate_update": status.FORBIDDEN,
        "certificate_delete": status.FORBIDDEN,
        "certificate_approve": status.FORBIDDEN,
    }

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_supervisor_user):  # noqa: D102
        api_client.force_authenticate(user=t_supervisor_user)
