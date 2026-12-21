from datetime import datetime, time

from django.db import migrations, models
from django.utils import timezone


def copy_dates(apps, schema_editor):
    task_model = apps.get_model("tasks", "Task")
    tasks = task_model.objects.using(schema_editor.connection.alias)
    for task in tasks.only("pk", "deadline").iterator(chunk_size=500):
        deadline = task.deadline
        if timezone.is_aware(deadline):
            deadline = timezone.localtime(deadline, timezone.get_default_timezone())
        tasks.filter(pk=task.pk).update(deadline_date=deadline.date())


def restore_datetimes(apps, schema_editor):
    task_model = apps.get_model("tasks", "Task")
    tasks = task_model.objects.using(schema_editor.connection.alias)
    for task in tasks.only("pk", "deadline_date").iterator(chunk_size=500):
        deadline = datetime.combine(task.deadline_date, time.min)
        if timezone.is_aware(timezone.now()):
            deadline = timezone.make_aware(deadline, timezone.get_default_timezone())
        tasks.filter(pk=task.pk).update(deadline=deadline)


class Migration(migrations.Migration):
    dependencies = [("tasks", "0008_order_tasks")]

    operations = [
        migrations.AlterField(
            model_name="task", name="deadline", field=models.DateTimeField(null=True),
        ),
        migrations.AddField(
            model_name="task", name="deadline_date", field=models.DateField(null=True),
        ),
        migrations.RunPython(copy_dates, restore_datetimes),
        migrations.RemoveField(model_name="task", name="deadline"),
        migrations.RenameField(
            model_name="task", old_name="deadline_date", new_name="deadline",
        ),
        migrations.AlterField(
            model_name="task", name="deadline", field=models.DateField(),
        ),
    ]
