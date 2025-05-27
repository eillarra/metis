import factory

from metis.models.stages.questionings import Questioning

from .projects import ProjectFactory


class QuestioningFactory(factory.django.DjangoModelFactory):
    """Factory for Questioning model."""

    class Meta:  # noqa: D106
        model = Questioning

    project = factory.SubFactory(ProjectFactory)
    start_at = factory.Faker(
        "date_time_between", start_date="-2days", end_date="-1days", tzinfo=factory.Faker("pytimezone")
    )
    end_at = factory.Faker(
        "date_time_between", start_date="+3days", end_date="+7days", tzinfo=factory.Faker("pytimezone")
    )
