from django.db import migrations


N8_SUFFIX = "_N8"


def _without_n8(data: dict) -> dict | None:
    """Drop the values that refer to the removed N8 option.

    The timetable grid was a multiple grid, so its values are a flat list of
    ``<row>_<option>`` items; nothing else holds a ``*_N8`` value.

    :param data: The stored response data.
    :returns: The cleaned data, or None when the data holds no N8 value.
    """
    cleaned = {}
    changed = False

    for key, value in data.items():
        if isinstance(value, list) and any(isinstance(item, str) and item.endswith(N8_SUFFIX) for item in value):
            value = [item for item in value if not (isinstance(item, str) and item.endswith(N8_SUFFIX))]
            changed = True
        cleaned[key] = value

    return cleaned if changed else None


def remove_n8_values(apps, schema_editor) -> None:
    """Drop the timetable values that still refer to the removed N8 option.

    N8 was taken out of the timetable grid of the place forms, so a stored value like
    ``donderdag_N8`` can never match the form again. The info sheets and the responses
    that were copied from them are cleaned here; from now on, saving a response drops
    such values by itself.

    :param apps: The app registry of the migration.
    :param schema_editor: The schema editor of the migration.
    """
    for model_name in ("InfoSheet", "FormResponse"):
        model = apps.get_model("metis", model_name)

        for obj in model.objects.only("id", "data").iterator():
            if not isinstance(obj.data, dict):
                continue

            data = _without_n8(obj.data)
            if data is not None:
                model.objects.filter(pk=obj.pk).update(data=data)


class Migration(migrations.Migration):
    dependencies = [
        ("metis", "0086_unset_umbrella_mentors"),
    ]

    operations = [
        migrations.RunPython(code=remove_n8_values, reverse_code=migrations.RunPython.noop),
    ]
