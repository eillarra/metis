from typing import TYPE_CHECKING
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from django.urls import reverse

from metis.models.base import BaseModel
from metis.models.rel.signatures import SignaturesMixin


if TYPE_CHECKING:
    from ..rel.signatures import Signature


class CertificateData(SignaturesMixin, BaseModel):
    """Certificate data for an internship."""

    internship = models.OneToOneField("metis.Internship", related_name="certificate_data", on_delete=models.CASCADE)
    is_approved = models.BooleanField(default=False)
    data = models.JSONField(default=dict)

    uuid = models.UUIDField(default=uuid4, editable=False, unique=True)

    class Meta:  # noqa: D106
        db_table = "metis_internship_certificate_data"

    def clean(self) -> None:
        """Validate the certificate data."""
        if self.is_approved:
            raise ValidationError("Cannot modify approved certificate data.")

    @classmethod
    def approve(cls, certificate_data: "CertificateData", signature: "Signature") -> None:
        """Approve certificate data, without calling clean() on the model. A signature is required."""
        if not signature or not signature.content_object == certificate_data:
            raise ValidationError("A signature is required to approve certificate data.")

        if not certificate_data.is_approved:
            from metis.models.stages.internships import Internship

            cls.objects.filter(id=certificate_data.id).update(is_approved=True)  # type: ignore
            Internship.update_tags(certificate_data.internship, type="certificate")

    def get_generated_file_url(self) -> str:
        """Get the URL for the generated PDF file of the certificate."""
        return reverse("certificate_pdf", args=[self.uuid])


@receiver(post_save, sender=CertificateData)
def post_save_timesheet(sender, instance, **kwargs):
    """Update the timesheet tags of the associated internship when certificate data is saved."""
    from metis.services.mailer.certificates import schedule_certificate_notification

    sync_certificate_tags(instance)

    if not instance.is_approved:
        schedule_certificate_notification(instance)


@receiver(post_delete, sender=CertificateData)
def post_delete_timesheet(sender, instance, **kwargs):
    """Update the timesheet tags of the associated internship when certificate data is deleted."""
    sync_certificate_tags(instance)


def sync_certificate_tags(instance):
    """Sync the timesheet tags of the associated internship."""
    from metis.models.stages.internships import Internship

    Internship.update_tags(instance.internship, type="certificate")
