from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView

from tasks.models import Task


class TaskListView(LoginRequiredMixin, ListView):
    model = Task
    template_name = "task_list.html"
    context_object_name = "tasks"
    login_url = "admin:login"