import factory

from metis.models.rel.forms import FormResponse

from ..stages.project_places import ProjectPlaceFactory
from ..stages.questionings import QuestioningFactory


class FormResponseFactory(factory.django.DjangoModelFactory):
    """Factory for FormResponse model. Pass the object the response is about as `content_object`."""

    class Meta:  # noqa: D106
        model = FormResponse

    questioning = factory.SubFactory(QuestioningFactory)
    content_object = factory.SubFactory(ProjectPlaceFactory)
