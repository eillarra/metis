import base64
import os
import secrets
from typing import TYPE_CHECKING
from uuid import uuid4

from boto3.exceptions import Boto3Error
from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from django.urls import reverse
from django.utils.text import slugify

from metis.models.base import TagsMixin
from metis.services.file_guard import check_file_access
from metis.services.s3 import delete_s3_object


if TYPE_CHECKING:
    from django.http import HttpRequest

    from metis.models.users import User


def _absolute_url(url: str) -> str:
    """Build an absolute URL from a relative path using the current Site.

    Used by shared-file URL helpers when no ``request`` is available (e.g. when
    rendering email templates outside a request cycle), so links are clickable
    without a manual ``{{ base_url }}`` prefix.

    :param url: A relative URL path (e.g. ``/shared/...``).
    :returns: An absolute URL (``https://<site.domain><url>``), or the input
        unchanged if it is already absolute.
    """
    if url.startswith(("http://", "https://")):
        return url

    from django.contrib.sites.models import Site

    domain = Site.objects.get_current().domain
    return f"https://{domain}{url}"


def append_files_tags(obj, *, tags: list[str]) -> list[str]:
    """For an object, process the tags."""
    tags = [tag for tag in tags if not tag.startswith("files.")]

    tags.append(f"files.count:{obj.files.count()}")

    if hasattr(obj, "_meta") and obj._meta.model_name == "place":
        place_file_types_uploaded = set()

        for file in obj.files.all():
            for file_tag in file.tags:
                if file_tag.startswith("_type:"):
                    file_type = file_tag.replace("_type:", "")
                    place_file_types_uploaded.add(file_type)

        tags = [tag for tag in tags if not tag.endswith(":uploaded")]

        for file_type in place_file_types_uploaded:
            tags.append(f"{file_type}:uploaded")

    return tags


def get_upload_path(instance, filename) -> str:
    """Get the upload path for a file.

    Generates a unique, collision-free path using the instance's type, content type,
    object ID, and a slugified filename with URL-safe unique identifier.

    :param instance: The File model instance being saved.
    :param filename: The original filename uploaded by the user.
    :returns: A safe, unique file path for storage.
    """
    unique_id = base64.urlsafe_b64encode(secrets.token_bytes(6)).decode("utf-8").rstrip("=")
    name, ext = os.path.splitext(filename)
    clean_name = slugify(name)[:50]

    if not clean_name:  # Fallback for empty or non-ASCII filenames
        clean_name = "file"

    clean_ext = ext.lower() if ext else ""
    new_filename = f"{clean_name}_{unique_id}{clean_ext}"

    return f"private/{instance.content_type_id}/{instance.object_id}/{new_filename}"


class File(TagsMixin, models.Model):
    """A file attached to a model."""

    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, related_name="files")
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    file = models.FileField(upload_to=get_upload_path)
    position = models.PositiveSmallIntegerField(default=0)
    version = models.PositiveSmallIntegerField(default=1)
    description = models.TextField(default="", blank=True)

    uuid = models.UUIDField(default=uuid4, editable=False, unique=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:  # noqa: D106
        db_table = "metis_rel_file"
        indexes = [models.Index(fields=["file"])]
        ordering = ["content_type", "object_id", "position"]

    def __str__(self) -> str:
        return f"{self.file.name} (v{self.version})"

    def delete(self, *args, **kwargs):
        """Delete the file from S3 before deleting the model."""
        try:
            delete_s3_object(self.s3_object_key)
        except Boto3Error:
            pass
        super().delete(*args, **kwargs)

    def is_accessible_by_user(self, user: "User") -> bool:
        """Check if the file is accessible by the user."""
        if self.file.name.startswith("public/"):
            return True
        return check_file_access(self, user)

    def is_visible_for_target_group(self, target_group: str) -> bool:
        """Check if the file is visible for the target group."""
        return any(tag.startswith(f"_visible:{target_group}") for tag in self.tags)

    @property
    def s3_object_key(self):
        """The S3 object key."""
        return self.file.name

    @property
    def url(self):
        """The URL to the file."""
        return reverse("media_file", args=[self.file.name])

    def generate_secure_secret(self) -> str:
        """Generate a secure secret hash unique to this file.

        Uses file UUID + creation timestamp + SECRET_KEY for maximum security.
        Each file has a completely unique secret, even within the same parent object.

        :returns: A secure secret hash string (24 characters).
        """
        from hashlib import sha256

        from django.conf import settings

        timestamp = str(int(self.created_at.timestamp()))
        secret_input = f"{self.uuid}{timestamp}{settings.SECRET_KEY}"
        return sha256(secret_input.encode()).hexdigest()[:24]

    def get_shared_url(self, request: "HttpRequest | None" = None) -> str:
        """Get secure shared URL for this file.

        When no ``request`` is provided, an absolute URL is built from the
        current Django ``Site`` domain. This lets email templates render
        clickable links without a manual ``{{ base_url }}`` prefix.

        :param request: The HTTP request for building absolute URLs.
        :returns: The secure shared URL for this file.
        :raises ValueError: If public access is not allowed for this file type.
        """
        if not self._is_public_access_allowed():
            raise ValueError("Public access not allowed for this file")

        url = reverse(
            "shared_file",
            kwargs={
                "uuid": str(self.uuid),  # Use file's UUID, not parent's
                "secret": self.generate_secure_secret(),
                "file": self.file.name,
            },
        )

        if request:
            return request.build_absolute_uri(url)
        return _absolute_url(url)

    def _is_public_access_allowed(self) -> bool:
        """Check if public access is allowed for this file.

        :returns: True if public access is allowed, False otherwise.
        """
        category = self._get_file_category()
        if not category:
            return False

        content_object = self.content_object
        if not content_object or not hasattr(content_object, "configuration"):
            return False

        try:
            config = content_object.configuration
            file_types = config.get("file_types", []) if isinstance(config, dict) else getattr(config, "file_types", [])

            for file_type in file_types:
                if isinstance(file_type, dict):
                    code = file_type.get("code")
                    allow_public_access = file_type.get("allow_public_access", False)
                else:
                    code = getattr(file_type, "code", None)
                    allow_public_access = getattr(file_type, "allow_public_access", False)

                if code == category:
                    return allow_public_access

            return False
        except Exception:
            return False

    def _get_file_category(self) -> str | None:
        """Extract file category from tags.

        :returns: The file category or None if not found.
        """
        for tag in self.tags:
            if tag.startswith("_type:"):
                return tag.split(":", 1)[1]
        return None


@receiver(post_save, sender=File)
def post_save_file(sender, instance, **kwargs):
    """Update the file tags of the associated object when a file is saved."""
    sync_file_tags(instance)


@receiver(post_delete, sender=File)
def post_delete_file(sender, instance, **kwargs):
    """Update the file tags of the associated object when a file is deleted."""
    sync_file_tags(instance)


def sync_file_tags(instance):
    """Sync the file tags of the associated object."""
    from metis.models import Internship, Place

    for Model in [Internship, Place]:
        if isinstance(instance.content_object, Model):
            Model.update_tags(instance.content_object, type="files")
            break


class FilesMixin(models.Model):
    """A mixin to add files to a model."""

    files = GenericRelation(File)

    class Meta:  # noqa: D106
        abstract = True

    def get_latest_files(self, target_group: str | None = None) -> list[File]:
        """Return the latest version only of each file.

        We are not dealing with a lot of files and DISTINCT ON is not supported by MySQL,
        so this should fine to get the latest version of the files.
        """
        valid_target_groups = {"place", "student", "mentor"}
        files = self.files.all()

        if target_group:
            if target_group not in valid_target_groups:
                raise ValueError(f"Invalid target group: {target_group}")

            files = files.filter(tags__contains=[f"_visible:{target_group}"])

        """
        TODO: remove code that deals with codes and versions, as we will simply use tags.
        versions = {}

        for file in files:
            versions[file.code] = max(versions.get(file.code, 0), file.version)

        return [file for file in files if file.code and file.version == versions[file.code]]
        """

        return files


class SecretFileMixin(models.Model):
    """Mixin for models that need secret file URLs.

    Models using this mixin must have a 'uuid' field defined.
    """

    class Meta:
        """Meta configuration for SecretFileMixin."""

        abstract = True

    def __getattr__(self, name: str) -> object:
        """Generate shared file URL methods dynamically.

        Supports patterns:
        - get_shared_url_{category}: Returns URL to shared file view

        :param name: The method name being accessed.
        :returns: The dynamically generated method.
        :raises AttributeError: If the method name doesn't match expected patterns.
        """
        if name.startswith("get_shared_url_"):
            category = name.replace("get_shared_url_", "")
            return lambda request=None: self._get_shared_url(category, request)

        raise AttributeError(f"'{self.__class__.__name__}' object has no attribute '{name}'")

    def _get_shared_url(self, category: str, request: "HttpRequest | None" = None) -> str:
        """Get shared URL for a file category using secure file-level UUIDs and secrets.

        When the file category does not exist for this object, or public access is
        not allowed, a ``#not-found-{category}`` placeholder is returned instead of
        raising. The ``#``-prefixed format avoids conflicts with markdown link
        syntax (``[text]({{ tag }})`` would otherwise render as ``[text]([code])``
        — a broken link). This keeps email rendering resilient: a template
        referencing a project-specific file type still renders (looking worse)
        when sent for a project that does not have that file type.

        :param category: The file category (e.g., 'media', 'pdf').
        :param request: The HTTP request for building absolute URLs.
        :returns: The shared URL for the file category, or a ``#not-found-{category}`` placeholder.
        """
        file_obj = self._get_shared_file(category)

        if not file_obj:
            return f"#not-found-{category}"

        try:
            return file_obj.get_shared_url(request)
        except ValueError:
            return f"#not-found-{category}"

    def _get_shared_file(self, category: str) -> "File | None":
        """Get file object for a category.

        :param category: The file category.
        :returns: The file object or None if not found.
        """
        from django.contrib.contenttypes.models import ContentType

        tag = f"_type:{category}"

        try:
            return File.objects.filter(
                tags__contains=[tag],  # JSONField contains lookup for list
                content_type=ContentType.objects.get_for_model(self),
                object_id=self.pk,
            ).first()
        except Exception:
            return None
