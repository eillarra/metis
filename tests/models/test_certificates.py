import pytest
from django.core.exceptions import ValidationError

from metis.models.stages.certificates import CertificateData
from metis.utils.factories import InternshipFactory, MentorFactory, StudentFactory


@pytest.fixture
def internship(db, t_project, now):
    """Return an Internship instance."""
    # now is Arrow UTC instance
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
        start_date=now.date(),
        end_date=now.shift(days=7).date(),
    )
    MentorFactory.create(internship=internship)
    return internship


@pytest.mark.django_db
@pytest.mark.parametrize(
    "period_config, certificate_data",
    [
        (
            {
                "certificate_items": [
                    {"code": "item1", "label": {"en": "Item 1", "nl": "Item 1"}},
                    {"code": "item1", "label": {"en": "Item 1", "nl": "Item 1"}},
                ]
            },
            {"item1": "01:00"},
        ),
        (
            {
                "certificate_items": [
                    {"code": "item1", "label": {"en": "Item 1", "nl": "Item 1"}},
                    {"code": "item2", "label": {"en": "Item 2", "nl": "Item 2"}},
                ]
            },
            {"item1": "01:00", "item2": "02:00"},
        ),
    ],
)
def test_valid_data(period_config, certificate_data, internship):  # noqa: D103
    internship.period.confg = period_config
    internship.period.save()

    certificate_data = CertificateData(internship=internship, data=certificate_data)
    certificate_data.full_clean()
    certificate_data.save()
    assert certificate_data.is_approved is False


@pytest.mark.django_db
@pytest.mark.parametrize(
    "period_config, certificate_data",
    [
        (
            {
                "certificate_items": [
                    {"code": "item1", "label": {"en": "Item 1", "nl": "Item 1"}},
                    {"code": "item1", "label": {"en": "Item 1", "nl": "Item 1"}},
                ]
            },
            {"item10": "01:00"},
        ),
    ],
)
def test_invalid_data(period_config, certificate_data, internship):  # noqa: D103
    internship.period.confg = period_config
    internship.period.save()

    certificate_data = CertificateData(internship=internship, data=certificate_data)
    certificate_data.full_clean()
    certificate_data.save()
    assert certificate_data.is_approved is False


@pytest.mark.django_db
def test_invalid_is_approved(internship):  # noqa: D103
    certificate_data = CertificateData(internship=internship, is_approved=True, data={})

    with pytest.raises(ValidationError):
        certificate_data.clean()
