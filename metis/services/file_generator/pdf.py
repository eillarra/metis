from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.template.backends.django import Template as BackendTemplate
from django.template.loader import get_template
from django.views import View
from weasyprint import CSS, HTML
from weasyprint.text.fonts import FontConfiguration


class PdfResponse(HttpResponse):
    """Custom HttpResponse class to return PDF files."""

    def __init__(self, content: bytes = b"", as_attachment: bool = False, filename: str = "", *args, **kwargs):
        self.as_attachment = as_attachment
        self.filename = filename
        kwargs.setdefault("content_type", "application/pdf")
        super().__init__(content, *args, **kwargs)


class PdfDocument:
    """Class to generate PDF files from Django templates."""

    stylesheets: list[CSS]

    def __init__(self, request: HttpRequest, template: str | BackendTemplate, context: dict):
        self._request = request
        self._response = PdfResponse()
        self.template = template if isinstance(template, BackendTemplate) else get_template(template)  # for testing
        self.context = context
        self.font_config = FontConfiguration()
        self.load_default_styles()

    def load_default_styles(self) -> None:
        """Load default CSS styles for the PDF document."""
        self.stylesheets = [
            CSS(filename=settings.SITE_ROOT / "static" / "css" / "pdf.css", font_config=self.font_config),
        ]

    def set_extra_styles(self, extra_stylesheets: list[CSS]) -> None:
        """Add extra CSS styles to the PDF document."""
        self.stylesheets.extend(extra_stylesheets)

    @property
    def response(self) -> PdfResponse:
        """The PDF response object."""
        html = self.template.render(self.context)
        pdf_writer = HTML(string=html, base_url=self._request.build_absolute_uri())
        pdf_writer.write_pdf(self._response, stylesheets=self.stylesheets, font_config=self.font_config)
        return self._response


class PdfView(View):
    """Base class for views that generate PDF files."""

    template_name: str

    def get_template_name(self) -> str:
        """Get the template name."""
        return self.template_name

    def get_context_data(self, **kwargs) -> dict:
        """Get the context data for the PDF file."""
        return {}

    def get(self, request, *args, **kwargs):
        """Get a response with an PDF file for the internship."""
        pdf = PdfDocument(request, self.get_template_name(), self.get_context_data())
        return pdf.response
