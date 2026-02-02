import factory

from metis.models.stages.project_places import ProjectPlace, ProjectPlaceAvailability

from ..places import PlaceFactory
from .projects import PeriodFactory, ProjectFactory


class ProjectPlaceFactory(factory.django.DjangoModelFactory):
    """Factory for ProjectPlace model."""

    class Meta:  # noqa: D106
        model = ProjectPlace

    project = factory.SubFactory(ProjectFactory)
    place = factory.SubFactory(PlaceFactory)


class ProjectPlaceAvailabilityFactory(factory.django.DjangoModelFactory):
    """Factory for ProjectPlaceAvailability model."""

    class Meta:  # noqa: D106
        model = ProjectPlaceAvailability

    project_place = factory.SubFactory(ProjectPlaceFactory)
    period = factory.SubFactory(PeriodFactory)
    min = 0
    max = 1
