from django.contrib.contenttypes.fields import GenericRelation
from django.db import models, transaction
from django.db.utils import IntegrityError

from .rel.snapshots import Snapshot, save_snapshot
from .validators import validate_list_of_strings


class CreateOrPassMixin(models.Manager):
    """A manager mixin to create or pass when the insert violates a constraint (typically a duplicate).

    This is useful when we are dealing with models that use the GenericForeignKey `content_object` field,
    where `get_or_create` is not available.
    """

    def create_or_pass(self, **kwargs) -> models.Model | None:
        """Create a new instance or return None if the insert violates a constraint."""
        try:
            # Savepoint: the failed insert must not poison a surrounding transaction.
            with transaction.atomic():
                return self.create(**kwargs)
        except IntegrityError:
            return None


class NonEditableMixin(models.Model):
    """Models with this mixin can only be created, never edited."""

    class Meta:  # noqa: D106
        abstract = True

    def save(self, *args, **kwargs) -> None:
        """Raise an error if we try to edit an existing model.

        :raises ValueError: If the model is not new.
        """
        if self.pk:
            raise ValueError("This model is not editable.")
        super().save(*args, **kwargs)


class TagsMixin(models.Model):
    """A mixin to add tags to a model."""

    tags = models.JSONField(default=list, validators=[validate_list_of_strings])

    class Meta:  # noqa: D106
        abstract = True


class BaseModel(models.Model):
    """Base model for models that require auditing."""

    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        "metis.User",
        related_name="%(class)s_created_by",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
    )
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        "metis.User",
        related_name="%(class)s_updated_by",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
    )
    snapshots = GenericRelation(Snapshot)

    class Meta:  # noqa: D106
        abstract = True

    def save(self, *args, **kwargs) -> None:
        """TODO: find the best way of always enforcing checks."""
        if not self.pk and not self.updated_by:
            self.updated_by = self.created_by
        # self.full_clean()
        super().save(*args, **kwargs)
        save_snapshot(self.__class__, self, user=self.updated_by)
