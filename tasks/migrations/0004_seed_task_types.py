from django.db import migrations


def seed_task_types(apps, schema_editor):
    task_type = apps.get_model("tasks", "TaskType")
    for name in ("Bug", "New feature", "Breaking change", "Refactoring", "QA"):
        task_type.objects.using(schema_editor.connection.alias).get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [("tasks", "0003_task_created_by")]
    operations = [migrations.RunPython(seed_task_types, migrations.RunPython.noop)]
