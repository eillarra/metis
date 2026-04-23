from django.db import migrations


def convert_to_utf8mb4(apps, schema_editor) -> None:
    """Convert the database and all its tables to utf8mb4 to support 4-byte Unicode (emojis, etc.)."""
    if schema_editor.connection.vendor != "mysql":
        return

    db_name = schema_editor.connection.settings_dict["NAME"]
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(f"ALTER DATABASE `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.execute("SHOW TABLES")
        tables = [row[0] for row in cursor.fetchall()]
        for table in tables:
            cursor.execute(f"ALTER TABLE `{table}` CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")


class Migration(migrations.Migration):  # noqa: D101
    dependencies = [
        ("metis", "0080_clean_project"),
    ]

    operations = [
        migrations.RunPython(convert_to_utf8mb4, migrations.RunPython.noop),
    ]
