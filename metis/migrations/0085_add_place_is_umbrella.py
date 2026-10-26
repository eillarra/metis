from django.db import migrations, models


def mark_umbrella_places(apps, schema_editor) -> None:
    """Mark the places that already have member places as umbrella places."""
    place_model = apps.get_model("metis", "Place")
    # Materialise the ids first: MySQL refuses an UPDATE whose subquery reads the
    # table being updated.
    parent_ids = list(place_model.objects.filter(children__isnull=False).values_list("id", flat=True))
    place_model.objects.filter(id__in=parent_ids).update(is_umbrella=True)


class Migration(migrations.Migration):
    dependencies = [
        ("metis", "0084_sparta_unmanaged"),
    ]

    operations = [
        migrations.AddField(
            model_name="place",
            name="is_umbrella",
            field=models.BooleanField(default=False),
        ),
        migrations.RunPython(code=mark_umbrella_places, reverse_code=migrations.RunPython.noop),
    ]
