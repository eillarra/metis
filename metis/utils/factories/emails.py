import factory

from .stages.projects import ProjectFactory


class EmailTemplateFactory(factory.django.DjangoModelFactory):
    """Factory for EmailTemplate model."""

    class Meta:  # noqa: D106
        model = "metis.EmailTemplate"

    code = factory.Sequence(lambda n: f"template-{n}")
    subject = factory.Faker("sentence")
    body = factory.Faker("text")
    add_office_in_bcc = factory.Faker("boolean")
    language = factory.Faker("language_code")


class EmailLogFactory(factory.django.DjangoModelFactory):
    """Factory for EmailLog model."""

    class Meta:  # noqa: D106
        model = "metis.EmailLog"

    project = factory.SubFactory(ProjectFactory)
