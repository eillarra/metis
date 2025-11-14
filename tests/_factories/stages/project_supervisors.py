import factory

from ..users import UserFactory
from .projects import ProjectFactory


class ProjectSupervisorFactory(factory.django.DjangoModelFactory):
    """Factory for ProjectSupervisor model."""

    class Meta:  # noqa: D106
        model = "metis.ProjectSupervisor"

    project = factory.SubFactory(ProjectFactory)
    user = factory.SubFactory(UserFactory)
