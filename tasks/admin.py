from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from tasks.models import Position, Project, Tag, Task, TaskType, Team, Worker


@admin.register(Worker)
class WorkerAdmin(UserAdmin):
    fieldsets = (*UserAdmin.fieldsets, ("Work", {"fields": ("position",)}))
    add_fieldsets = (
        *UserAdmin.add_fieldsets,
        ("Work", {"fields": ("position",)}),
    )


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "task_type",
        "priority",
        "deadline",
        "is_completed",
    )
    list_filter = ("task_type", "priority", "is_completed")
    filter_horizontal = ("assigned_to", "tags")
    readonly_fields = ("created_by",)

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(TaskType)
class TaskTypeAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return request.user.is_superuser


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    filter_horizontal = ("members",)


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    filter_horizontal = ("teams",)


@admin.register(Position)
class PositionAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
