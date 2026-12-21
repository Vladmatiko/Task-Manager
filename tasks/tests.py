from datetime import timedelta

from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from tasks.models import Position, Project, Tag, Task, TaskType, Team, Worker


class TaskWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.worker = Worker.objects.create_user(username="alex")
        cls.colleague = Worker.objects.create_user(username="maya")
        cls.admin = Worker.objects.create_superuser(username="admin")
        cls.task_type = TaskType.objects.get(name="Bug")

    def add_task(self, name, assignee, **kwargs):
        task = Task.objects.create(
            name=name,
            description="Review the changes",
            deadline=timezone.localdate() + timedelta(days=1),
            task_type=self.task_type,
            **kwargs,
        )
        task.assigned_to.add(assignee)
        return task

    def test_guest_is_redirected_to_workspace_login(self):
        for route in (
            "task-list",
            "my-tasks",
            "task-create",
            "project-list",
            "team-list",
        ):
            with self.subTest(route=route):
                url = reverse(route)
                self.assertRedirects(
                    self.client.get(url), f"{reverse('login')}?next={url}"
                )

    def test_search_does_not_expand_personal_task_scope(self):
        assigned = self.add_task("Release checklist", self.worker)
        completed = self.add_task(
            "Regression tests", self.worker, is_completed=True
        )
        Task.objects.filter(pk=completed.pk).update(
            description="Review the release"
        )
        other = self.add_task("Release notes", self.colleague)
        self.add_task("Unrelated task", self.worker)
        self.client.force_login(self.worker)

        response = self.client.get(reverse("task-list"), {"q": " RELEASE "})
        self.assertCountEqual(
            response.context["tasks"], [assigned, completed, other]
        )
        response = self.client.get(reverse("my-tasks"), {"q": "release"})
        self.assertQuerySetEqual(response.context["open_tasks"], [assigned])
        self.assertQuerySetEqual(
            response.context["completed_tasks"], [completed]
        )

    def test_completion_requires_post_and_updates_personal_tasks(self):
        task = self.add_task("Fix dashboard", self.worker)
        self.client.force_login(self.worker)
        url = reverse("task-complete", args=[task.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertRedirects(
            self.client.post(url), reverse("task-detail", args=[task.pk])
        )
        task.refresh_from_db()
        self.assertTrue(task.is_completed)
        response = self.client.get(reverse("my-tasks"))
        self.assertQuerySetEqual(response.context["completed_tasks"], [task])

    def test_task_creation_records_current_worker(self):
        self.client.force_login(self.worker)
        response = self.client.post(
            reverse("task-create"),
            {
                "name": "First task",
                "description": "Review the changes",
                "deadline": "2027-01-15",
                "priority": "high",
                "task_type": self.task_type.pk,
                "assigned_to": [self.worker.pk, self.colleague.pk],
                "created_by": self.admin.pk,
            },
        )
        task = Task.objects.get(name="First task")
        self.assertRedirects(response, reverse("task-detail", args=[task.pk]))
        self.assertEqual(task.created_by, self.worker)
        self.assertCountEqual(
            task.assigned_to.all(), [self.worker, self.colleague]
        )

    def test_type_option_requires_superuser_and_does_not_create_task(self):
        url = reverse("task-type-option-create")
        self.client.force_login(self.worker)
        self.assertEqual(
            self.client.post(url, {"name": "Internal work"}).status_code, 403
        )

        self.client.force_login(self.admin)
        response = self.client.post(url, {"name": "Internal work"})
        task_type = TaskType.objects.get(name="Internal work")
        self.assertJSONEqual(
            response.content, {"id": task_type.pk, "name": task_type.name}
        )
        self.assertFalse(Task.objects.exists())

    def test_tag_option_normalizes_name_and_does_not_change_tasks(self):
        self.client.force_login(self.worker)
        task = self.add_task("Existing title", self.worker)
        url = reverse("tag-option-create")
        response = self.client.post(url, {"name": "Release Review"})
        tag = Tag.objects.get(name="release-review")
        self.assertJSONEqual(
            response.content, {"id": tag.pk, "name": tag.name}
        )
        self.assertEqual(
            self.client.post(url, {"name": "!!!"}).status_code, 400
        )
        self.assertFalse(task.tags.exists())

    def test_project_and_team_pages_show_their_links(self):
        self.client.force_login(self.worker)
        project = Project.objects.create(name="Dashboard")
        team = Team.objects.create(name="Product")
        team.members.add(self.worker)
        project.teams.add(team)
        task = self.add_task("Included task", self.worker, project=project)
        other = self.add_task("Unrelated task", self.worker)

        url = reverse("project-detail", args=[project.pk])
        response = self.client.get(url)
        self.assertContains(response, team.name)
        self.assertContains(response, task.name)
        self.assertNotContains(response, other.name)
        self.assertContains(self.client.get(reverse("team-list")), url)

    def test_project_and_worker_creation_use_admin_permissions(self):
        routes = ("admin:tasks_project_add", "admin:tasks_worker_add")
        self.client.force_login(self.worker)
        for route in routes:
            self.assertEqual(self.client.get(reverse(route)).status_code, 302)
        self.client.force_login(self.admin)
        for route in routes:
            self.assertEqual(self.client.get(reverse(route)).status_code, 200)

    def test_unrelated_worker_cannot_edit_or_complete_task(self):
        task = self.add_task("Assigned task", self.worker)
        self.client.force_login(self.colleague)
        detail = self.client.get(reverse("task-detail", args=[task.pk]))
        self.assertNotContains(detail, "Edit task")
        self.assertNotContains(detail, "Mark complete")

        edit_url = reverse("task-update", args=[task.pk])
        self.assertEqual(self.client.get(edit_url).status_code, 404)
        self.assertEqual(self.client.post(edit_url).status_code, 404)
        response = self.client.post(
            edit_url, {"action": "add-tag", "tag-name": "blocked-tag"}
        )
        self.assertEqual(response.status_code, 404)
        self.assertFalse(Tag.objects.filter(name="blocked-tag").exists())
        self.assertEqual(
            self.client.post(
                reverse("task-complete", args=[task.pk])
            ).status_code,
            404,
        )
        task.refresh_from_db()
        self.assertFalse(task.is_completed)

    def test_creator_assignee_and_staff_can_edit_and_complete_tasks(self):
        staff = Worker.objects.create_user(username="staff", is_staff=True)
        for user in (self.worker, self.colleague, staff):
            with self.subTest(user=user):
                task = self.add_task(
                    "Assigned task", self.worker, created_by=self.colleague
                )
                self.client.force_login(user)
                self.assertEqual(
                    self.client.get(
                        reverse("task-update", args=[task.pk])
                    ).status_code,
                    200,
                )
                response = self.client.post(
                    reverse("task-complete", args=[task.pk])
                )
                self.assertRedirects(
                    response, reverse("task-detail", args=[task.pk])
                )
                task.refresh_from_db()
                self.assertTrue(task.is_completed)

    def test_creator_and_staff_can_confirm_and_delete_tasks(self):
        staff = Worker.objects.create_user(
            username="delete-staff", is_staff=True
        )
        for user in (self.colleague, staff, self.admin):
            with self.subTest(user=user):
                task = self.add_task(
                    "Delete this task", self.worker, created_by=self.colleague
                )
                url = reverse("task-delete", args=[task.pk])
                self.client.force_login(user)

                self.assertContains(self.client.get(url), task.name)
                self.assertEqual(self.client.delete(url).status_code, 405)
                self.assertTrue(Task.objects.filter(pk=task.pk).exists())
                self.assertRedirects(
                    self.client.post(url), reverse("task-list")
                )
                self.assertFalse(Task.objects.filter(pk=task.pk).exists())

    def test_assignee_and_unrelated_worker_cannot_delete_task(self):
        task = self.add_task("Keep this task", self.worker)
        url = reverse("task-delete", args=[task.pk])
        outsider = Worker.objects.create_user(username="outsider")
        for user in (self.worker, outsider):
            with self.subTest(user=user):
                self.client.force_login(user)
                detail = self.client.get(
                    reverse("task-detail", args=[task.pk])
                )
                self.assertNotContains(detail, "Delete task")
                self.assertEqual(self.client.get(url).status_code, 404)
                self.assertEqual(self.client.post(url).status_code, 404)
        self.assertTrue(Task.objects.filter(pk=task.pk).exists())

    def test_guest_cannot_open_confirmation_or_delete_task(self):
        task = self.add_task("Keep this task", self.worker)
        url = reverse("task-delete", args=[task.pk])
        login_url = f"{reverse('login')}?next={url}"

        self.assertRedirects(self.client.get(url), login_url)
        self.assertRedirects(self.client.post(url), login_url)
        self.assertTrue(Task.objects.filter(pk=task.pk).exists())

    def test_delete_requires_valid_csrf_token_even_for_creator(self):
        task = self.add_task(
            "Delete after confirmation", self.worker, created_by=self.worker
        )
        url = reverse("task-delete", args=[task.pk])
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.worker)

        confirmation = client.get(url)
        self.assertContains(confirmation, 'name="csrfmiddlewaretoken"')
        self.assertEqual(client.post(url).status_code, 403)
        self.assertTrue(Task.objects.filter(pk=task.pk).exists())

        token = client.cookies["csrftoken"].value
        response = client.post(url, {"csrfmiddlewaretoken": token})
        self.assertRedirects(response, reverse("task-list"))
        self.assertFalse(Task.objects.filter(pk=task.pk).exists())

    def test_dashboard_counts_tasks_and_keeps_visits_in_session(self):
        self.add_task("Closed task", self.worker, is_completed=True)
        self.add_task("Open task", self.worker)
        self.client.force_login(self.worker)

        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.context["task_count"], 2)
        self.assertEqual(response.context["completed_count"], 1)
        self.assertEqual(response.context["visits"], 1)
        self.assertEqual(
            self.client.get(reverse("dashboard")).context["visits"], 2
        )

    def test_worker_can_reopen_only_a_task_they_can_edit(self):
        task = self.add_task("Completed task", self.worker, is_completed=True)
        url = reverse("task-reopen", args=[task.pk])
        self.client.force_login(self.colleague)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.client.force_login(self.worker)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertRedirects(
            self.client.post(url), reverse("task-detail", args=[task.pk])
        )
        task.refresh_from_db()
        self.assertFalse(task.is_completed)

    def test_positions_are_readable_but_protected_when_used(self):
        position = Position.objects.create(name="Developer")
        self.worker.position = position
        self.worker.save(update_fields=["position"])
        self.client.force_login(self.worker)
        self.assertContains(
            self.client.get(reverse("position-list")), "Developer"
        )
        url = reverse("position-delete", args=[position.pk])
        self.assertEqual(self.client.post(url).status_code, 403)

        self.client.force_login(self.admin)
        self.assertContains(self.client.post(url), "This entry is in use")
        self.assertTrue(Position.objects.filter(pk=position.pk).exists())
        self.worker.position = None
        self.worker.save(update_fields=["position"])
        self.assertRedirects(self.client.post(url), reverse("position-list"))

    def test_only_superusers_can_create_types_in_the_directory(self):
        url = reverse("task-type-create")
        self.client.force_login(self.worker)
        self.assertEqual(
            self.client.post(url, {"name": "Review"}).status_code, 403
        )
        self.client.force_login(self.admin)
        self.assertRedirects(
            self.client.post(url, {"name": "Review"}),
            reverse("task-type-list"),
        )
        self.assertTrue(TaskType.objects.filter(name="Review").exists())

    def test_task_type_in_use_cannot_be_deleted(self):
        self.add_task("Keep task type", self.worker)
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("task-type-delete", args=[self.task_type.pk])
        )
        self.assertContains(response, "This entry is in use")
        self.assertTrue(TaskType.objects.filter(pk=self.task_type.pk).exists())

    def test_superuser_can_create_worker_with_hashed_password(self):
        url = reverse("worker-create")
        password = "a-locally-tested-password"
        data = {
            "username": "new-worker",
            "password1": password,
            "password2": password,
        }
        self.client.force_login(self.worker)
        self.assertEqual(self.client.post(url, data).status_code, 403)
        self.client.force_login(self.admin)
        self.assertRedirects(
            self.client.post(url, data), reverse("worker-list")
        )
        self.assertTrue(
            Worker.objects.get(username="new-worker").check_password(password)
        )

    def test_superuser_cannot_delete_own_account_from_worker_directory(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("worker-delete", args=[self.admin.pk])
        )
        self.assertContains(response, "You cannot delete the account")
        self.assertTrue(Worker.objects.filter(pk=self.admin.pk).exists())
