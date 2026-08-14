from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.generic import View
from requests.exceptions import HTTPError

from metis.models.rel.files import File
from metis.services.s3 import get_s3_response


class MediaFileBaseView(View):
    """Base view for serving private S3 files."""

    def get_object(self) -> File:
        """Get the file object."""
        if not hasattr(self, "object"):
            self.object = get_object_or_404(File, file=self.kwargs.get("file"))
        return self.object

    @method_decorator(never_cache)
    def get(self, request, *args, **kwargs):
        """Serve the file."""
        file = self.get_object()

        try:
            res = get_s3_response(file.s3_object_key)
        except HTTPError as exc:
            raise Http404("File not found.") from exc

        return HttpResponse(
            res.raw,
            headers={
                "Content-Disposition": f'inline; filename="{file.file.name}"',
                "Content-Length": res.headers["Content-Length"],
                "Content-Type": res.headers["Content-Type"],
            },
        )


class MediaFileView(MediaFileBaseView):
    """Private view for serving private S3 files.

    Permissions are checked if needed.
    """

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):  # noqa: D102
        if not request.user.has_file_access(self.get_object()):  # type: ignore
            raise PermissionDenied("You don't have the necessary permissions to access this file.")
        return super().dispatch(request, *args, **kwargs)


class SharedFileView(MediaFileBaseView):
    """View for serving files via secure shared URLs using file-level UUIDs and secrets."""

    def dispatch(self, request, *args, **kwargs):  # noqa: D102
        file_obj = self.get_object()

        if not file_obj:
            raise Http404("File not found.")

        file_uuid = self.kwargs.get("uuid")
        secret = self.kwargs.get("secret")

        if file_obj.uuid != file_uuid:
            raise Http404("File UUID does not match.")

        if file_obj.generate_secure_secret() != secret:
            raise PermissionDenied("Invalid secret for file.")

        if not file_obj._is_public_access_allowed():
            raise PermissionDenied("Public access not allowed for this file type.")

        return super().dispatch(request, *args, **kwargs)


class LegacyMediaFileRedirectView(View):
    """Redirect old media file URLs (both internship and project) to new shared file URLs.

    Converts old URLs with parent object UUIDs to new file-level UUIDs:
    OLD: /path/{parent_uuid}/{parent_secret}/{file_path}
    NEW: /shared/{file_uuid}/{file_secret}/{file_path}
    """

    def get(self, request, *args, **kwargs):
        """Redirect to the new shared file URL."""
        from django.http import Http404
        from django.shortcuts import redirect

        file_path = kwargs.get("file")

        try:
            file_obj = File.objects.get(file=file_path)

            if not file_obj._is_public_access_allowed():
                raise Http404("File not found or not accessible")

            return redirect(file_obj.get_shared_url(request), permanent=True)

        except File.DoesNotExist as exc:
            raise Http404("File not found") from exc
        except Exception as exc:
            raise Http404("File not found or not accessible") from exc
