from typing import TYPE_CHECKING

from django.contrib.contenttypes.models import ContentType
from django.core.signing import BadSignature, Signer
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, render
from django.views import View

from metis.models.rel.forms import FormResponse, InfoSheet
from metis.models.stages.project_places import ProjectPlace
from metis.models.stages.questionings import Questioning


if TYPE_CHECKING:
    from metis.models.users import User


class QuestioningUpdateInfoSheetConfirmationView(View):
    """View to confirm that the info sheet is up to date."""

    def get(self, request, token):
        signer = Signer()

        try:
            original = signer.unsign(token)
            parts = original.split(":")
        except BadSignature, ValueError:
            return HttpResponseBadRequest("Invalid token")

        # Links sent before the confirming user was added to the token only hold two parts.
        if len(parts) not in {2, 3}:
            return HttpResponseBadRequest("Invalid token")

        qid, ppid = parts[0], parts[1]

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
        defaults = {"data": data}
        confirming_user = self.get_confirming_user(project_place, parts[2] if len(parts) == 3 else None)
        if confirming_user is not None:
            defaults["updated_by"] = confirming_user

        FormResponse.objects.update_or_create(
            questioning=questioning,
            content_type=ContentType.objects.get_for_model(project_place),
            object_id=project_place.pk,
            defaults=defaults,
        )

        return render(request, "site/questionings/uptodate_confirmed.html")

    @staticmethod
    def get_confirming_user(project_place: ProjectPlace, user_id: str | None) -> User | None:
        """Return the contact that opened the link, if it still belongs to the place.

        :param project_place: The project place the confirmation is about.
        :param user_id: The signed user ID from the link, if the link carries one.
        :returns: The contact's user, or None when the link has no known user.
        """
        if user_id is None or not user_id.isdigit():
            return None

        contact = project_place.place.contacts.select_related("user").filter(user_id=user_id).first()
        return contact.user if contact else None
