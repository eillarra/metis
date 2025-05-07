from typing import TYPE_CHECKING

from django.db import models

from ..base import BaseModel
from ..rel.remarks import RemarksMixin


if TYPE_CHECKING:
    from ..educations import Education


class ProjectSupervisor(RemarksMixin, BaseModel):
    """A supervisor for Metis project internships.

    This is a UGent contact that is not necessarily a education office contact.
    But it is a contact that can be assigned to a student or an internship, with supervision rights.
    """

    project = models.ForeignKey("metis.Project", related_name="supervisors", on_delete=models.CASCADE)
    user = models.ForeignKey("metis.User", related_name="supervisor_set", on_delete=models.CASCADE)

    class Meta:  # noqa: D106
        db_table = "metis_project_supervisors"
        unique_together = ["project", "user"]

    def __str__(self) -> str:
        return f"{self.user} ({self.project.name})"

    def can_be_managed_by(self, user) -> bool:
        """Check if the user can manage this assessor."""
        return self.education.can_be_managed_by(user)

    @property
    def education(self) -> "Education":
        """Education of the ProjectSupervisor (shortcut)."""
        return self.project.education
