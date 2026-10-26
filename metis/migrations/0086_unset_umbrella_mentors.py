from django.db import migrations


def unset_umbrella_mentors(apps, schema_editor) -> None:
    """Clear the mentor flag on the contacts of umbrella places.

    An umbrella place groups member places and its contacts manage the group, so
    they do not mentor internships themselves. The rollout adds the internship lead
    as an admin explicitly; this migration does not promote anyone.

    :param apps: The app registry of the migration.
    :param schema_editor: The schema editor of the migration.
    """
    contact_model = apps.get_model("metis", "Contact")
    contact_model.objects.filter(place__is_umbrella=True, is_mentor=True).update(is_mentor=False)


class Migration(migrations.Migration):
    dependencies = [
        ("metis", "0085_add_place_is_umbrella"),
    ]

    operations = [
        migrations.RunPython(code=unset_umbrella_mentors, reverse_code=migrations.RunPython.noop),
    ]
