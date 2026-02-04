from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.redirects.models import Redirect
from django.core.exceptions import PermissionDenied
from django.http import HttpResponsePermanentRedirect
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator

from metis.models.stages.internships import Internship
from metis.services.custom_context_processor.law import get_stageoverzicht_context
from metis.services.file_generator.pdf import PdfView


def process_extra_context(internship: Internship, config: dict) -> dict:
    """Process extra context for the PDF."""
    try:
        return {
            "pdfs/_custom/law/internship_stageoverzicht.html": get_stageoverzicht_context(internship, config),
        }[config["template"]]
    except KeyError:
        return {}


class InternshipPdfBaseView(PdfView):
    """Internship PDF view."""

    def get_object(self, queryset=None) -> Internship:
        """Get the internship."""
        if not hasattr(self, "object"):
            self.object = get_object_or_404(Internship, uuid=self.kwargs.get("uuid"))
        return self.object

    def get_custom_timesheets_config(self) -> dict:
        """Get the custom timesheets template code and full name."""
        if not hasattr(self, "custom_timesheets_config"):
            try:
                discipline_id = self.get_object().discipline_id
                timesheets = self.get_object().education.configuration["timesheets"]
                self.custom_timesheets_config = next(
                    (
                        c
                        for c in timesheets
                        if c.get("discipline_id") == discipline_id or c.get("discipline_id") is None
                    ),
                    {},  # noqa: E501
                )
            except AttributeError:
                self.custom_timesheets_config = {}

        return self.custom_timesheets_config

    def get_template_name(self) -> str:
        """Get the template name."""
        timesheets_config = self.get_custom_timesheets_config()
        if (
            timesheets_config
            and timesheets_config["template"]
            and timesheets_config["code"] == self.kwargs.get("template_code")
        ):
            return timesheets_config["template"]

        code = self.kwargs.get("template_code")
        return f"pdfs/internship_{code}.html"

    def get_context_data(self, **kwargs) -> dict:
        """Get a response with an PDF file for the internship."""
        timesheets_config = self.get_custom_timesheets_config()

        if (
            timesheets_config
            and timesheets_config["template"]
            and timesheets_config["code"] == self.kwargs.get("template_code")
        ):
            # TODO: use timesheets_config.get("visible", [])) to check access more granularly
            return {
                **process_extra_context(self.get_object(), timesheets_config),
                **{
                    "file_title": timesheets_config["title"].get(self.request.LANGUAGE_CODE, timesheets_config["code"]),
                    "internship": self.get_object(),
                },
            }

        return {"internship": self.get_object()}


class InternshipPdfView(InternshipPdfBaseView):
    """Internship PDF view."""

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):  # noqa: D102
        if not self.get_object().can_be_viewed_by(request.user):
            messages.error(request, "You don't have access to this document.")
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)


class InternshipPdfSecretView(InternshipPdfBaseView):
    """Internship PDF view, accessed using a secret link."""

    def dispatch(self, request, *args, **kwargs):  # noqa: D102
        if self.get_object().secret != kwargs.get("secret"):
            if Redirect.objects.filter(old_path=request.path).exists():  # manage legacy sha1 links
                return HttpResponsePermanentRedirect(Redirect.objects.get(old_path=request.path).new_path)
            messages.error(request, "You don't have access to this document.")
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)
