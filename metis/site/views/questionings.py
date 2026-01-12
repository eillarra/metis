from django.contrib.contenttypes.models import ContentType
from django.core.signing import BadSignature, Signer
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, render
from django.views import View

from metis.models.rel.forms import FormResponse, InfoSheet
from metis.models.stages.project_places import ProjectPlace
from metis.models.stages.questionings import Questioning


class QuestioningUpdateInfoSheetConfirmationView(View):
    """View to confirm that the info sheet is up to date."""

    def get(self, request, token):
        signer = Signer()

        try:
            original = signer.unsign(token)
            qid, ppid = original.split(":")
        except (BadSignature, ValueError):
            return HttpResponseBadRequest("Invalid token")

        questioning = get_object_or_404(Questioning, pk=qid)
        project_place = get_object_or_404(ProjectPlace, pk=ppid)

        info_sheet = (
            InfoSheet.objects.filter(
                content_type=ContentType.objects.get_for_model(project_place.place),
                object_id=project_place.place.id,
            )
            .order_by("-updated_at")
            .first()
        )
        data = info_sheet.data if info_sheet else {}

        # Create or update the response
        # Note: We use update_or_create to avoid duplicates, although usually each response is unique.
        # But if they click the link multiple times, we just update it.
        FormResponse.objects.update_or_create(
            questioning=questioning,
            content_type=ContentType.objects.get_for_model(project_place),
            object_id=project_place.pk,
            defaults={
                "data": data,
                # We could set validated_by or other fields if needed, but keeping it simple.
            },
        )

        return render(request, "site/questionings/uptodate_confirmed.html")
