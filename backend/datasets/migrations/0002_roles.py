from django.db import migrations


def add_roles(apps, schema_editor):
    groups = apps.get_model("auth", "Group").objects.using(schema_editor.connection.alias)
    for name in ("Viewer", "Editor", "Curator", "Admin"):
        groups.get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [("datasets", "0001_initial")]
    operations = [migrations.RunPython(add_roles, migrations.RunPython.noop)]
