from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import JsonResponse
from django.views.generic import FormView

from .forms import TagForm, TaskTypeForm
from .models import Tag, TaskType


class CreateOptionView(LoginRequiredMixin, FormView):
    http_method_names = ["post"]
    model = None

    def form_valid(self, form):
        option, _ = self.model.objects.get_or_create(
            name=form.cleaned_data["name"]
        )
        return JsonResponse({"id": option.pk, "name": option.name})

    def form_invalid(self, form):
        return JsonResponse({"error": form.errors["name"][0]}, status=400)


class TagOptionView(CreateOptionView):
    model = Tag
    form_class = TagForm


class TaskTypeOptionView(UserPassesTestMixin, CreateOptionView):
    model = TaskType
    form_class = TaskTypeForm

    def test_func(self):
        return self.request.user.is_superuser
