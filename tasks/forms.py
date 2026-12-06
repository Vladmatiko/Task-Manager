from django import forms

from tasks.models import Task


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ["name", "description", "deadline", "priority", "task_type", "project", "assigned_to", "tags"]
        widgets = {
            "deadline": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }


class TaskTypeForm(forms.Form):
    name = forms.CharField(max_length=100)


class TagForm(forms.Form):
    name = forms.SlugField(max_length=80)
