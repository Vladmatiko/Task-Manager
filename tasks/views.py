from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import (
    ListView,
    DetailView,
    CreateView,
    UpdateView,
    DeleteView,
    TemplateView,
)

from tasks.forms import TaskForm
from tasks.models import Position, Project, Task, TaskType, Team, Worker


def search_tasks(tasks, query):
    if query:
        return tasks.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )
    return tasks


def editable_tasks(user):
    if user.is_staff or user.is_superuser:
        return Task.objects.all()
    return Task.objects.filter(
        Q(created_by=user) | Q(assigned_to=user)
    ).distinct()


def deletable_tasks(user):
    if user.is_staff or user.is_superuser:
        return Task.objects.all()
    return Task.objects.filter(created_by=user)


class TaskListView(LoginRequiredMixin, ListView):
    model = Task
    template_name = "task_list.html"
    context_object_name = "tasks"

    def get_queryset(self):
        query = self.request.GET.get("q", "").strip()
        return search_tasks(
            super()
            .get_queryset()
            .select_related("created_by", "project")
            .prefetch_related("tags"),
            query,
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["query"] = self.request.GET.get("q", "").strip()
        return context


class TaskDetailView(LoginRequiredMixin, DetailView):
    queryset = Task.objects.select_related(
        "created_by", "project", "task_type"
    ).prefetch_related("assigned_to", "tags")
    template_name = "task_detail.html"
    context_object_name = "task"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["can_modify_task"] = (
            editable_tasks(self.request.user)
            .filter(pk=self.object.pk)
            .exists()
        )
        context["can_delete_task"] = (
            deletable_tasks(self.request.user)
            .filter(pk=self.object.pk)
            .exists()
        )
        return context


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

    def get_queryset(self):
        return editable_tasks(self.request.user)

    def get_success_url(self):
        return reverse("task-detail", kwargs={"pk": self.object.pk})


class TaskDeleteView(LoginRequiredMixin, DeleteView):
    model = Task
    template_name = "task_confirm_delete.html"
    success_url = reverse_lazy("task-list")
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        return deletable_tasks(self.request.user)


class TaskCompleteView(LoginRequiredMixin, View):

    def post(self, request, pk):
        task = get_object_or_404(editable_tasks(request.user), pk=pk)
        Task.objects.filter(pk=task.pk, is_completed=False).update(
            is_completed=True
        )
        return redirect("task-detail", pk=task.pk)


class MyTasksView(LoginRequiredMixin, TemplateView):
    template_name = "my_tasks.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["query"] = self.request.GET.get("q", "").strip()
        tasks = search_tasks(
            self.request.user.tasks.select_related(
                "created_by", "project"
            ).prefetch_related("tags"),
            context["query"],
        )
        context["open_tasks"] = tasks.filter(is_completed=False)
        context["completed_tasks"] = tasks.filter(is_completed=True)
        return context


class ProjectListView(LoginRequiredMixin, ListView):
    queryset = Project.objects.prefetch_related("teams")
    template_name = "project_list.html"
    context_object_name = "projects"


class ProjectDetailView(LoginRequiredMixin, DetailView):
    queryset = Project.objects.prefetch_related("teams")
    template_name = "project_detail.html"
    context_object_name = "project"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["tasks"] = self.object.tasks.select_related(
            "created_by", "project"
        ).prefetch_related("tags")
        return context


class TeamListView(LoginRequiredMixin, ListView):
    queryset = Team.objects.prefetch_related("members", "projects")
    template_name = "team_list.html"
    context_object_name = "teams"


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        visits = self.request.session.get("dashboard_visits", 0) + 1
        self.request.session["dashboard_visits"] = visits
        context.update(
            task_count=Task.objects.count(),
            completed_count=Task.objects.filter(is_completed=True).count(),
            worker_count=Worker.objects.count(),
            position_count=Position.objects.count(),
            type_count=TaskType.objects.count(),
            visits=visits,
        )
        return context


class TaskReopenView(LoginRequiredMixin, View):
    def post(self, request, pk):
        task = get_object_or_404(editable_tasks(request.user), pk=pk)
        Task.objects.filter(pk=task.pk, is_completed=True).update(
            is_completed=False
        )
        return redirect("task-detail", pk=task.pk)
