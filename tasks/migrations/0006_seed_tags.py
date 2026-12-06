from django.db import migrations


def seed_tags(apps, schema_editor):
    tag = apps.get_model("tasks", "Tag")
    for name in ("landing-page-layout", "python-refactoring"):
        tag.objects.using(schema_editor.connection.alias).get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [("tasks", "0005_tag_task_tags")]
    operations = [migrations.RunPython(seed_tags, migrations.RunPython.noop)]
