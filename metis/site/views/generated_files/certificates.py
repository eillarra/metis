from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views import View

from metis.models import CertificateData
from metis.services.file_generator.pdf import PdfDocument
from metis.utils.dates import minutes_to_hm, sum_times


class CertificatePdfView(View):
    """View to generate a PDF for a certificate."""

    template_name = "pdfs/certificate.html"

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        """Check if the user has permission to view the certificate."""
        certificate_data = self.get_object()

        if (
            not certificate_data.is_approved
            or not certificate_data.internship.is_successful
            or not (
                certificate_data.internship.student.user == request.user
                or certificate_data.internship.project.education.can_be_managed_by(request.user)
            )
        ):
            raise PermissionDenied

        return super().dispatch(request, *args, **kwargs)

    def get_object(self, queryset=None) -> CertificateData:
        """Retrieve the CertificateData object based on the UUID from the URL."""
        if not hasattr(self, "object"):
            self.object = get_object_or_404(CertificateData, uuid=self.kwargs.get("uuid"))
        return self.object

    def get(self, request, *args, **kwargs):
        """Generate and return the PDF response for the certificate.

        We want to get the information of all internships that happened before the current internship,
        and that have a CertificateData object associated with them, and approved,
        so they are included in the PDF.

        First, we retrieve the internship_history for the student, and then filter it to get the internships
        that have a CertificateData object associated with them and are approved
        (or the internship associated with the certificate).
        """
        associated_internship = self.get_object().internship
        all_internships = (
            associated_internship.student.get_internship_history(definitive_only=True)
            .filter(certificate_data__is_approved=True)
            .exclude(start_date__gt=associated_internship.start_date)
        )
        context = {
            "object": self.get_object(),
            "all_internships": all_internships,
            "total_duration": minutes_to_hm(sum_times([internship.certificate_hm for internship in all_internships])),
        }
        pdf = PdfDocument(request, self.template_name, context)
        return pdf.response
