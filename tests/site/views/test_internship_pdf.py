"""Tests for the generated internship PDF views."""

from datetime import time
from unittest.mock import patch

import pytest
from django.urls import reverse

from metis.models import Education, Internship, Project
from metis.site.views.generated_files.internships import STAGEOVERZICHT_TEMPLATE
from tests._factories import InternshipFactory, StudentFactory, TimesheetFactory


pytestmark = pytest.mark.site

STAGEOVERZICHT_FORM = {
    "fieldsets": [
        {
            "fields": [
                {
                    "type": "composite",
                    "code": "dagboek",
                    "label": {"nl": "Dagboek", "en": "Logbook"},
                    "fields": [
                        {
                            "type": "select",
                            "code": "stoornis",
                            "label": {"nl": "Stoornis", "en": "Disorder"},
                            "options": [
                                {
                                    "value": "gehoorstoornissen",
                                    "label": {"nl": "Gehoorstoornissen", "en": "Hearing disorders"},
                                }
                            ],
                        },
                        {
                            "type": "select",
                            "code": "kv",
                            "label": {"nl": "Kinderen / volwassenen", "en": "Children / adults"},
                            "options": [{"value": "k1", "label": {"nl": "Kinderen", "en": "Children"}}],
                        },
                        {
                            "type": "select",
                            "code": "dt",
                            "label": {"nl": "Diagnostiek / therapie", "en": "Diagnostics / therapy"},
                            "options": [{"value": "d1", "label": {"nl": "Diagnostiek", "en": "Diagnostics"}}],
                        },
                        {
                            "type": "select",
                            "code": "oz",
                            "label": {"nl": "Observatie / zelfstandig", "en": "Observation / independent"},
                            "options": [{"value": "o1", "label": {"nl": "Observatie", "en": "Observation"}}],
                        },
                    ],
                }
            ]
        }
    ]
}


def _timesheets_stageoverzicht_config() -> dict:
    """Return the timesheets config for the shared stageoverzicht template."""
    return {
        "code": "stageoverzicht",
        "title": {"nl": "Stageoverzicht", "en": "Internship overview"},
        "template": STAGEOVERZICHT_TEMPLATE,
        "visible": ["student"],
        "form": STAGEOVERZICHT_FORM,
    }


def _logbook_config() -> dict:
    """Return a timesheets config for another template, used as a decoy."""
    return {
        "code": "logboek",
        "title": {"nl": "Logboek", "en": "Logbook"},
        "template": "pdfs/internship_logboek.html",
        "form": {
            "fieldsets": [
                {
                    "fields": [
                        {
                            "type": "text",
                            "code": "remarks",
                            "label": {"nl": "Opmerkingen", "en": "Remarks"},
                        }
                    ]
                }
            ]
        },
    }


def _configure_stageoverzicht(
    education: Education, *, include_generated: bool = True, timesheets: list[dict] | None = None
) -> None:
    """Configure the education with the shared stageoverzicht template."""
    education.config = {
        **(education.config or {}),
        "generated_document_types": [
            {
                "code": "stageoverzicht",
                "title": {"nl": "Generated stageoverzicht", "en": "Generated internship overview"},
                "template": STAGEOVERZICHT_TEMPLATE,
            }
        ]
        if include_generated
        else [],
        "timesheets": timesheets if timesheets is not None else [_timesheets_stageoverzicht_config()],
    }
    education.save()


def _create_internship_with_timesheet(project: Project) -> Internship:
    """Create an internship with one timesheet and a dagboek entry."""
    internship = InternshipFactory(project=project, student=StudentFactory(project=project))
    TimesheetFactory(
        internship=internship,
        date=internship.start_date,
        start_time_am=time(9, 0),
        end_time_am=time(10, 30),
        data={
            "dagboek": [
                {
                    "beginuur": "09:00",
                    "einduur": "10:00",
                    "stoornis": "gehoorstoornissen",
                    "dt": "d1",
                    "kv": "k1",
                    "oz": "o1",
                }
            ]
        },
    )
    return internship


@pytest.fixture(autouse=True)
def pdf_writer():
    """Skip the PDF layout, which is slow: the template is still rendered."""
    with patch("metis.services.file_generator.pdf.HTML") as writer:
        yield writer


@pytest.mark.django_db
def test_generated_stageoverzicht_includes_timesheet_context(client, pdf_writer, t_project):
    """A stageoverzicht listed as a generated document still gets the timesheet table."""
    internship = _create_internship_with_timesheet(t_project)
    _configure_stageoverzicht(internship.education)
    client.force_login(internship.student.user)

    response = client.get(
        reverse("internship_pdf", kwargs={"uuid": internship.uuid, "template_code": "stageoverzicht"})
    )

    assert response.status_code == 200
    html = pdf_writer.call_args.kwargs["string"]
    assert "Generated stageoverzicht" in html
    assert "Gehoorstoornissen" in html
    assert "1:00" in html
    assert "0:30" in html


@pytest.mark.django_db
def test_timesheets_stageoverzicht_includes_timesheet_context(client, pdf_writer, t_project):
    """The timesheets configuration path keeps rendering the stageoverzicht table."""
    internship = _create_internship_with_timesheet(t_project)
    _configure_stageoverzicht(internship.education, include_generated=False)
    client.force_login(internship.student.user)

    response = client.get(
        reverse("internship_pdf", kwargs={"uuid": internship.uuid, "template_code": "stageoverzicht"})
    )

    assert response.status_code == 200
    html = pdf_writer.call_args.kwargs["string"]
    assert "Stageoverzicht" in html
    assert "Gehoorstoornissen" in html
    assert "1:00" in html
    assert "0:30" in html


@pytest.mark.django_db
def test_timesheets_stageoverzicht_uses_matching_timesheets_config(client, pdf_writer, t_project):
    """Use the timesheets config for the stageoverzicht code, not the first config for the discipline."""
    internship = _create_internship_with_timesheet(t_project)
    _configure_stageoverzicht(
        internship.education,
        include_generated=False,
        timesheets=[_logbook_config(), _timesheets_stageoverzicht_config()],
    )
    client.force_login(internship.student.user)

    response = client.get(
        reverse("internship_pdf", kwargs={"uuid": internship.uuid, "template_code": "stageoverzicht"})
    )

    assert response.status_code == 200
    html = pdf_writer.call_args.kwargs["string"]
    assert "Stageoverzicht" in html
    assert "Gehoorstoornissen" in html


@pytest.mark.django_db
def test_generated_stageoverzicht_falls_back_to_template_config(client, pdf_writer, t_project):
    """A generated stageoverzicht gets context when the timesheets entry keeps the default code."""
    internship = _create_internship_with_timesheet(t_project)
    default_code_config = {
        **_timesheets_stageoverzicht_config(),
        "code": "timesheets_extra",
    }
    _configure_stageoverzicht(
        internship.education,
        timesheets=[_logbook_config(), default_code_config],
    )
    client.force_login(internship.student.user)

    response = client.get(
        reverse("internship_pdf", kwargs={"uuid": internship.uuid, "template_code": "stageoverzicht"})
    )

    assert response.status_code == 200
    html = pdf_writer.call_args.kwargs["string"]
    assert "Generated stageoverzicht" in html
    assert "Gehoorstoornissen" in html
