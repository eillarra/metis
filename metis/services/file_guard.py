from metis import models


def check_file_access(file: "models.File", user: "models.User") -> bool:
    """Check if a user has access to a file.

    This is done in one place to have a better overview of the access control for private files.

    :param file: The File to check access for.
    :param user: The User to check access for.
    :returns: A bool indicating whether or not the user has access to the file.
    :raises NotImplementedError: No access control is implemented for the file's content object.
    """
    try:
        education = file.content_object.education  # type: ignore
        if education.can_be_managed_by(user):
            return True
    except AttributeError:
        pass

    visible: list[bool] = []

    if isinstance(file.content_object, models.Project):
        project: models.Project = file.content_object

        if project.can_be_managed_by(user) or project.supervisors.filter(user=user).exists():  # type: ignore
            # TODO: simplify this using a can_view_related_files method on the Project model
            return True

        if file.is_visible_for_target_group("place"):
            visible.append(models.Contact.objects.filter(place__in=project.places.all(), user=user).exists())

        if file.is_visible_for_target_group("student"):
            visible.append(models.Student.objects.filter(project=project, user=user).exists())

        return any(visible)

    if isinstance(file.content_object, models.Internship):
        internship: models.Internship = file.content_object

        if internship.can_be_managed_by(user) or internship.project.supervisors.filter(user=user).exists():
            # TODO: simplify this using a can_view_related_files method on the Internship model
            return True

        if file.is_visible_for_target_group("place"):
            visible.append(models.Contact.objects.filter(place=internship.place, user=user).exists())

        if file.is_visible_for_target_group("student"):
            visible.append(internship.student.user == user)  # type: ignore

        return any(visible)

    raise NotImplementedError("No access control implemented yet for this object type.")
