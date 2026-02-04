from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator

from metis.models import Signature
from metis.services.file_generator.pdf import PdfView


class SignaturePdfView(PdfView):
    template_name = "pdfs/signature.html"

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        if self.get_object().user != request.user:
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_object(self, queryset=None) -> Signature:
        if not hasattr(self, "object"):
            self.object = get_object_or_404(Signature, uuid=self.kwargs.get("uuid"))
        return self.object

    def get_context_data(self, **kwargs) -> dict:
        return {"object": self.get_object()}
