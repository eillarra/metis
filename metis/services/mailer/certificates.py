from typing import TYPE_CHECKING

from .base import get_template, schedule_template_email


if TYPE_CHECKING:
    from metis.models.stages.certificates import CertificateData


def schedule_certificate_notification(certificate_data: "CertificateData") -> None:
    """Schedule an email notification to educational office about a new certificate that was requested.

    :param certificate_data: The certificate data to notify about.
    """
    education = certificate_data.internship.project.education
    student = certificate_data.internship.student

    try:
        template = get_template(education, "certificate.approve")
    except ValueError:
        return

    schedule_template_email(
        template=template,
        to=[education.office_email],
        context={
            "education": education,
            "student": student,
            "internship": certificate_data.internship,
            "user": student.user,
            "project": certificate_data.internship.project,
            "period": certificate_data.internship.period,
            "place": certificate_data.internship.place,
        },
        log_project=certificate_data.internship.project,
        tags=["_type:certificate.approve"],
    )


def schedule_certificate_approved_notification(certificate_data: "CertificateData") -> None:
    """Schedule an email notification to the student about their certificate being approved.

    :param certificate_data: The certificate data to notify about.
    """
    education = certificate_data.internship.project.education
    student = certificate_data.internship.student

    try:
        template = get_template(education, "certificate.approved")
    except ValueError:
        return

    schedule_template_email(
        template=template,
        to=[student.user.email],
        context={
            "education": education,
            "student": student,
            "internship": certificate_data.internship,
            "user": student.user,
            "project": certificate_data.internship.project,
            "period": certificate_data.internship.period,
            "place": certificate_data.internship.place,
        },
        log_user=student.user,
        log_project=certificate_data.internship.project,
        tags=[
            "_type:certificate.approved",
            f"internship.id:{certificate_data.internship.id}",
        ],
    )
