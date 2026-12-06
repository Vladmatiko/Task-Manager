from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView

from tasks.forms import TaskForm
from tasks.models import Task


class TaskListView(LoginRequiredMixin, ListView):
    model = Task
    template_name = "task_list.html"
    context_object_name = "tasks"
    login_url = "admin:login"


class TaskDetailView(LoginRequiredMixin, DetailView):
    model = Task
    template_name = "task_detail.html"
    context_object_name = "task"
    login_url = "admin:login"


class TaskCreateView(LoginRequiredMixin, CreateView):
    model = Task
    form_class = TaskForm
    template_name = "task_form.html"
    login_url = "admin:login"

    def get_success_url(self):
        return reverse("task-detail", kwargs={"pk": self.object.pk})


class TaskUpdateView(LoginRequiredMixin, UpdateView):
    model = Task
    form_class = TaskForm
    template_name = "task_form.html"
    login_url = "admin:login"

    def get_success_url(self):
        return reverse("task-detail", kwargs={"pk": self.object.pk})

class TaskCompleteView(LoginRequiredMixin, View):
    login_url = "admin:login"

    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk)
        Task.objects.filter(pk=task.pk, is_completed=False).update(is_completed=True)
        return redirect("task-detail", pk=task.pk)
