import factory
from django.utils import timezone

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


class EmailPlanFactory(factory.django.DjangoModelFactory):
    """Factory for EmailPlan model."""

    class Meta:  # noqa: D106
        model = "metis.EmailPlan"

    project = factory.SubFactory(ProjectFactory)
    subject = factory.Faker("sentence", nb_words=4)
    content = factory.Faker("text")
    recipient_filters = factory.LazyAttribute(lambda obj: {"target_type": "students", "is_active": True})
    send_at = factory.LazyFunction(lambda: timezone.now() + timezone.timedelta(days=1))
    is_draft = True
    is_direct = False
    created_by = factory.SubFactory("tests._factories.users.UserFactory")
