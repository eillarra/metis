from django.contrib.contenttypes.fields import GenericRelation
from django.db import models, transaction
from django.db.utils import IntegrityError

from .rel.snapshots import Snapshot, save_snapshot
from .validators import validate_list_of_strings


MYSQL_ER_DUP_ENTRY = 1062


def _is_duplicate_entry(exc: IntegrityError) -> bool:
    """Whether an insert failed because a row with the same unique key exists already.

    MySQL (production) reports that with an error code, SQLite (tests) with a message.
    """
    return exc.args[:1] == (MYSQL_ER_DUP_ENTRY,) or "UNIQUE constraint failed" in str(exc)


class CreateOrPassMixin(models.Manager):
    """A manager mixin to create an instance, or pass when one with the same unique key exists already.

    This is useful when we are dealing with models that use the GenericForeignKey `content_object` field,
    where `get_or_create` is not available.
    """

    def create_or_pass(self, **kwargs) -> models.Model | None:
        """Create a new instance, unless one with the same unique key exists already.

        :returns: The new instance, or None if it existed already.
        :raises ValidationError: If the model refuses the values on saving.
        :raises IntegrityError: If the insert fails for any other reason than a duplicate.
        """
        try:
            # Savepoint: the failed insert must not poison a surrounding transaction.
            with transaction.atomic(using=self.db):
                return self.create(**kwargs)
        except IntegrityError as exc:
            if not _is_duplicate_entry(exc):
                raise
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
