from django.contrib.auth.mixins import (
    LoginRequiredMixin,
    PermissionRequiredMixin,
)
from django.db.models.deletion import ProtectedError
from django.urls import reverse
from django.views.generic import CreateView, DeleteView, ListView, UpdateView


class DirectoryListView(LoginRequiredMixin, ListView):
    template_name = "directory_list.html"
    context_object_name = "entries"
    slug = None

    @property
    def model_label(self):
        return self.model._meta.verbose_name

    def get_queryset(self):
        field = "username" if self.slug == "worker" else "name"
        return super().get_queryset().order_by(field)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["heading"] = self.model._meta.verbose_name_plural.capitalize()
        user = self.request.user
        model = self.model._meta.model_name
        if user.has_perm(f"tasks.add_{model}") and (
            model not in {"worker", "tasktype"} or user.is_superuser
        ):
            context["add_url"] = reverse(f"{self.slug}-create")
        if user.has_perm(f"tasks.change_{model}") and (
            model != "worker" or user.is_superuser
        ):
            context["update_route"] = f"{self.slug}-update"
        if user.has_perm(f"tasks.delete_{model}") and (
            model != "worker" or user.is_superuser
        ):
            context["delete_route"] = f"{self.slug}-delete"
        return context


class DirectoryPermissionMixin(LoginRequiredMixin, PermissionRequiredMixin):
    slug = None
    action = None
    superuser_only = False

    def has_permission(self):
        if self.superuser_only:
            return self.request.user.is_superuser
        return super().has_permission()

    def get_permission_required(self):
        return (f"tasks.{self.action}_{self.model._meta.model_name}",)

    def get_success_url(self):
        return reverse(f"{self.slug}-list")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["heading"] = (
            f"{self.action.capitalize()} {self.model._meta.verbose_name}"
        )
        context["cancel_url"] = self.get_success_url()
        return context


class DirectoryCreateView(DirectoryPermissionMixin, CreateView):
    action = "add"
    template_name = "directory_form.html"


class DirectoryUpdateView(DirectoryPermissionMixin, UpdateView):
    action = "change"
    template_name = "directory_form.html"


class DirectoryDeleteView(DirectoryPermissionMixin, DeleteView):
    action = "delete"
    template_name = "directory_confirm_delete.html"
    http_method_names = ["get", "post", "head", "options"]

    def form_valid(self, form):
        if self.slug == "worker" and self.object.pk == self.request.user.pk:
            form.add_error(
                None, "You cannot delete the account you are signed in with."
            )
            return self.form_invalid(form)
        try:
            return super().form_valid(form)
        except ProtectedError:
            form.add_error(None, "This entry is in use and cannot be deleted.")
            return self.form_invalid(form)
