"""
URL configuration for task_manager project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.urls import path

from tasks.views import (
    TaskListView,
    TaskDetailView,
    TaskCreateView,
    TaskUpdateView,
    TaskDeleteView,
    TaskCompleteView,
    MyTasksView,
)
from tasks.views import (
    DashboardView,
    ProjectListView,
    ProjectDetailView,
    TaskReopenView,
    TeamListView,
)

from tasks.directory_views import (
    DirectoryCreateView,
    DirectoryDeleteView,
    DirectoryListView,
    DirectoryUpdateView,
)
from tasks.forms import WorkerCreateForm
from tasks.models import Position, TaskType, Worker

from tasks.option_views import TagOptionView, TaskTypeOptionView

urlpatterns = [
    path("options/tags/", TagOptionView.as_view(), name="tag-option-create"),
    path(
        "options/task-types/",
        TaskTypeOptionView.as_view(),
        name="task-type-option-create",
    ),
    path(
        "workers/",
        DirectoryListView.as_view(model=Worker, slug="worker"),
        name="worker-list",
    ),
    path(
        "workers/add/",
        DirectoryCreateView.as_view(
            model=Worker,
            slug="worker",
            form_class=WorkerCreateForm,
            superuser_only=True,
        ),
        name="worker-create",
    ),
    path(
        "workers/<int:pk>/edit/",
        DirectoryUpdateView.as_view(
            model=Worker,
            slug="worker",
            fields=[
                "username",
                "first_name",
                "last_name",
                "email",
                "position",
            ],
            superuser_only=True,
        ),
        name="worker-update",
    ),
    path(
        "workers/<int:pk>/delete/",
        DirectoryDeleteView.as_view(
            model=Worker, slug="worker", superuser_only=True
        ),
        name="worker-delete",
    ),
    path(
        "task-types/",
        DirectoryListView.as_view(model=TaskType, slug="task-type"),
        name="task-type-list",
    ),
    path(
        "task-types/add/",
        DirectoryCreateView.as_view(
            model=TaskType,
            slug="task-type",
            fields=["name"],
            superuser_only=True,
        ),
        name="task-type-create",
    ),
    path(
        "task-types/<int:pk>/edit/",
        DirectoryUpdateView.as_view(
            model=TaskType, slug="task-type", fields=["name"]
        ),
        name="task-type-update",
    ),
    path(
        "task-types/<int:pk>/delete/",
        DirectoryDeleteView.as_view(model=TaskType, slug="task-type"),
        name="task-type-delete",
    ),
    path(
        "positions/",
        DirectoryListView.as_view(model=Position, slug="position"),
        name="position-list",
    ),
    path(
        "positions/add/",
        DirectoryCreateView.as_view(
            model=Position, slug="position", fields=["name"]
        ),
        name="position-create",
    ),
    path(
        "positions/<int:pk>/edit/",
        DirectoryUpdateView.as_view(
            model=Position, slug="position", fields=["name"]
        ),
        name="position-update",
    ),
    path(
        "positions/<int:pk>/delete/",
        DirectoryDeleteView.as_view(model=Position, slug="position"),
        name="position-delete",
    ),
    path("", DashboardView.as_view(), name="dashboard"),
    path("tasks/", TaskListView.as_view(), name="task-list"),
    path("tasks/mine/", MyTasksView.as_view(), name="my-tasks"),
    path("tasks/create/", TaskCreateView.as_view(), name="task-create"),
    path("tasks/<int:pk>/", TaskDetailView.as_view(), name="task-detail"),
    path("projects/", ProjectListView.as_view(), name="project-list"),
    path(
        "projects/<int:pk>/",
        ProjectDetailView.as_view(),
        name="project-detail",
    ),
    path("teams/", TeamListView.as_view(), name="team-list"),
    path(
        "tasks/<int:pk>/update/", TaskUpdateView.as_view(), name="task-update"
    ),
    path(
        "tasks/<int:pk>/delete/", TaskDeleteView.as_view(), name="task-delete"
    ),
    path(
        "tasks/<int:pk>/reopen/", TaskReopenView.as_view(), name="task-reopen"
    ),
    path(
        "tasks/<int:pk>/complete/",
        TaskCompleteView.as_view(),
        name="task-complete",
    ),
]
