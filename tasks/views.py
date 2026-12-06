from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView, TemplateView

from tasks.forms import TaskForm
from tasks.models import Task


def search_tasks(tasks, query):
    if query:
        return tasks.filter(Q(name__icontains=query) | Q(description__icontains=query))
    return tasks


class TaskListView(LoginRequiredMixin, ListView):
    model = Task
    template_name = "task_list.html"
    context_object_name = "tasks"

    def get_queryset(self):
        query = self.request.GET.get("q", "").strip()
        return search_tasks(super().get_queryset().select_related("created_by"), query)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["query"] = self.request.GET.get("q", "").strip()
        return context


class TaskDetailView(LoginRequiredMixin, DetailView):
    model = Task
    template_name = "task_detail.html"
    context_object_name = "task"


class TaskCreateView(LoginRequiredMixin, CreateView):
    model = Task
    form_class = TaskForm
    template_name = "task_form.html"

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("task-detail", kwargs={"pk": self.object.pk})


class TaskUpdateView(LoginRequiredMixin, UpdateView):
    model = Task
    form_class = TaskForm
    template_name = "task_form.html"

    def get_success_url(self):
        return reverse("task-detail", kwargs={"pk": self.object.pk})

class TaskCompleteView(LoginRequiredMixin, View):

    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk)
        Task.objects.filter(pk=task.pk, is_completed=False).update(is_completed=True)
        return redirect("task-detail", pk=task.pk)


class MyTasksView(LoginRequiredMixin, TemplateView):
    template_name = "my_tasks.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["query"] = self.request.GET.get("q", "").strip()
        tasks = search_tasks(self.request.user.tasks.select_related("created_by"), context["query"])
        context["open_tasks"] = tasks.filter(is_completed=False)
        context["completed_tasks"] = tasks.filter(is_completed=True)
        return context
