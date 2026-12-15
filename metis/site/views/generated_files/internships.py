import logging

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


logger = logging.getLogger(__name__)

STAGEOVERZICHT_TEMPLATE = "pdfs/_custom/law/internship_stageoverzicht.html"


def process_extra_context(internship: Internship, config: dict, template: str) -> dict:
    """Process extra context for the PDF.

    :param internship: The internship to get the extra context for.
    :param config: The timesheets configuration for the internship.
    :param template: The resolved template name for the PDF.
    :returns: The extra context for the template, or an empty dict.
    """
    if template != STAGEOVERZICHT_TEMPLATE:
        return {}
    try:
        return get_stageoverzicht_context(internship, config)
    except KeyError, IndexError, TypeError:
        logger.exception("Invalid stageoverzicht timesheets config for internship %s", internship.uuid)
        return {}


class InternshipPdfBaseView(PdfView):
    """Internship PDF view."""

    def get_object(self, queryset=None) -> Internship:
        """Get the internship."""
        if not hasattr(self, "object"):
            self.object = get_object_or_404(Internship, uuid=self.kwargs.get("uuid"))
        return self.object

    def get_custom_timesheets_config(self) -> dict:
        """Get the custom timesheets config for the current template code."""
        if not hasattr(self, "custom_timesheets_config"):
            try:
                code = self.kwargs.get("template_code")
                discipline_id = self.get_object().discipline_id
                timesheets = self.get_object().education.configuration["timesheets"]
                matches = [
                    config
                    for config in timesheets
                    if config.get("code") == code
                    and (config.get("discipline_id") == discipline_id or config.get("discipline_id") is None)
                ]
                self.custom_timesheets_config = matches[0] if matches else {}
            except AttributeError:
                self.custom_timesheets_config = {}

        return self.custom_timesheets_config

    def get_timesheets_config_for_template(self, template_name: str) -> dict:
        """Get the timesheets config that renders the given template.

        :param template_name: The resolved template name.
        :returns: The matching timesheets config, or an empty dict.
        """
        timesheets = self.get_object().education.configuration["timesheets"]
        discipline_id = self.get_object().discipline_id
        return next(
            (
                config
                for config in timesheets
                if config.get("template") == template_name
                and (config.get("discipline_id") == discipline_id or config.get("discipline_id") is None)
            ),
            {},
        )

    def get_generated_document_config(self) -> dict:
        """Get the generated document type config for the current template code.

        Looks up ``generated_document_types`` in the education configuration and
        returns the entry matching the current ``template_code`` (or an empty
        dict if none matches).

        :returns: The matching generated document type config dict, or ``{}``.
        """
        if not hasattr(self, "_generated_document_config"):
            code = self.kwargs.get("template_code")
            generated_types = self.get_object().education.configuration.get("generated_document_types", [])
            self._generated_document_config = next(
                (gdt for gdt in generated_types if gdt.get("code") == code),
                {},
            )

        return self._generated_document_config

    def get_template_name(self) -> str:
        """Get the template name.

        Resolution order:
        1. ``generated_document_types`` config ``template`` override (if set).
        2. Custom timesheets config template (if matching code).
        3. Generic ``pdfs/internship_{code}.html``.
        """
        generated_config = self.get_generated_document_config()
        if generated_config and generated_config.get("template"):
            return generated_config["template"]

        timesheets_config = self.get_custom_timesheets_config()
        if timesheets_config and timesheets_config.get("template"):
            return timesheets_config["template"]

        code = self.kwargs.get("template_code")
        return f"pdfs/internship_{code}.html"

    def get_context_data(self, **kwargs) -> dict:
        """Get a response with an PDF file for the internship."""
        internship = self.get_object()
        generated_config = self.get_generated_document_config()
        timesheets_config = self.get_custom_timesheets_config()

        if generated_config:
            context = {
                "file_title": generated_config["title"].get(self.request.LANGUAGE_CODE, generated_config["code"]),
                "internship": internship,
            }
        elif timesheets_config and timesheets_config.get("template"):
            # TODO: use timesheets_config.get("visible", [])) to check access more granularly
            context = {
                "file_title": timesheets_config["title"].get(self.request.LANGUAGE_CODE, timesheets_config["code"]),
                "internship": internship,
            }
        else:
            context = {"internship": internship}

        template_name = self.get_template_name()
        if template_name == STAGEOVERZICHT_TEMPLATE:
            stageoverzicht_config = (
                timesheets_config
                if timesheets_config.get("form")
                else self.get_timesheets_config_for_template(template_name)
            )
            if stageoverzicht_config and stageoverzicht_config.get("form"):
                context.update(process_extra_context(internship, stageoverzicht_config, template_name))
            else:
                logger.warning(
                    "Stageoverzicht PDF requested for internship %s without a usable timesheets config",
                    internship.uuid,
                )

        return context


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
