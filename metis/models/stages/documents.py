from django.db import models


class DocumentType(models.Model):
    """A document type that can be attached to a project internship.

    These are used to add metadata (tags) to the File objects attached to an internship.
    """

    project = models.ForeignKey("metis.Project", related_name="document_types", on_delete=models.CASCADE)
    period = models.ForeignKey("metis.Period", related_name="document_types", null=True, on_delete=models.SET_NULL)
    track = models.ForeignKey("metis.Track", related_name="document_types", null=True, on_delete=models.SET_NULL)

    code = models.CharField(max_length=255)
    name = models.CharField(max_length=255)
    accept = models.CharField(max_length=255, default=".pdf")
    submission_deadline = models.DateTimeField(null=True, blank=True)
    number_of_files = models.IntegerField(default=1)

    class Meta:  # noqa: D106
        db_table = "metis_project_document_types"
        unique_together = ["project", "period", "track", "code"]

    def __str__(self) -> str:
        return f"{self.name} ({self.project})"
