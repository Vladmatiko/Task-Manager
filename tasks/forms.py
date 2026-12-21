from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.utils.text import slugify

from tasks.models import Task, Worker


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = [
            "name",
            "description",
            "deadline",
            "priority",
            "task_type",
            "project",
            "assigned_to",
            "tags",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "assigned_to": forms.CheckboxSelectMultiple(),
            "tags": forms.CheckboxSelectMultiple(),
            "deadline": forms.DateInput(
                attrs={"type": "date"}, format="%Y-%m-%d"
            ),
        }


class TaskTypeForm(forms.Form):
    name = forms.CharField(max_length=100)


class TagForm(forms.Form):
    name = forms.CharField(max_length=80)

    def clean_name(self):
        name = slugify(self.cleaned_data["name"])
        if not name:
            raise forms.ValidationError(
                "Enter a name containing letters or numbers."
            )
        return name


class WorkerCreateForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Worker
        fields = ["username", "first_name", "last_name", "email", "position"]
