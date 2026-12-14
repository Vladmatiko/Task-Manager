from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from tasks.models import Project, Tag, Task, TaskType, Team, Worker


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
            deadline=timezone.now() + timedelta(days=1),
            task_type=self.task_type,
            **kwargs,
        )
        task.assigned_to.add(assignee)
        return task

    def test_guest_is_redirected_to_workspace_login(self):
        for route in ("task-list", "my-tasks", "task-create", "project-list", "team-list"):
            with self.subTest(route=route):
                url = reverse(route)
                self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")

    def test_search_does_not_expand_personal_task_scope(self):
        assigned = self.add_task("Release checklist", self.worker)
        completed = self.add_task("Regression tests", self.worker, is_completed=True)
        Task.objects.filter(pk=completed.pk).update(description="Review the release")
        other = self.add_task("Release notes", self.colleague)
        self.add_task("Unrelated task", self.worker)
        self.client.force_login(self.worker)

        response = self.client.get(reverse("task-list"), {"q": " RELEASE "})
        self.assertCountEqual(response.context["tasks"], [assigned, completed, other])
        response = self.client.get(reverse("my-tasks"), {"q": "release"})
        self.assertQuerySetEqual(response.context["open_tasks"], [assigned])
        self.assertQuerySetEqual(response.context["completed_tasks"], [completed])

    def test_completion_requires_post_and_updates_personal_tasks(self):
        task = self.add_task("Fix dashboard", self.worker)
        self.client.force_login(self.worker)
        url = reverse("task-complete", args=[task.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertRedirects(self.client.post(url), reverse("task-detail", args=[task.pk]))
        task.refresh_from_db()
        self.assertTrue(task.is_completed)
        response = self.client.get(reverse("my-tasks"))
        self.assertQuerySetEqual(response.context["completed_tasks"], [task])

    def test_task_creation_records_current_worker(self):
        self.client.force_login(self.worker)
        response = self.client.post(reverse("task-create"), {
            "name": "First task",
            "description": "Review the changes",
            "deadline": "2027-01-15",
            "priority": "high",
            "task_type": self.task_type.pk,
            "assigned_to": [self.worker.pk, self.colleague.pk],
            "created_by": self.admin.pk,
        })
        task = Task.objects.get(name="First task")
        self.assertRedirects(response, reverse("task-detail", args=[task.pk]))
        self.assertEqual(task.created_by, self.worker)
        self.assertCountEqual(task.assigned_to.all(), [self.worker, self.colleague])

    def test_inline_type_creation_checks_superuser_access_and_keeps_draft(self):
        data = {"action": "add-task-type", "task-type-name": "Internal work", "name": "Draft"}
        url = reverse("task-create")
        self.client.force_login(self.worker)
        self.assertEqual(self.client.post(url, data).status_code, 403)
        self.assertFalse(TaskType.objects.filter(name="Internal work").exists())

        self.client.force_login(self.admin)
        response = self.client.post(url, data)
        task_type = TaskType.objects.get(name="Internal work")
        self.assertEqual(response.context["form"]["name"].value(), "Draft")
        self.assertEqual(response.context["form"]["task_type"].value(), task_type.pk)
        self.assertFalse(Task.objects.exists())

    def test_worker_can_add_tag_without_saving_current_edits(self):
        self.client.force_login(self.worker)
        task = self.add_task("Existing title", self.worker)
        current_tag = Tag.objects.get(name="python-refactoring")
        response = self.client.post(reverse("task-update", args=[task.pk]), {
            "action": "add-tag", "tag-name": "release-review",
            "name": "Draft title", "tags": [current_tag.pk],
        })
        new_tag = Tag.objects.get(name="release-review")
        self.assertEqual(response.context["form"]["name"].value(), "Draft title")
        self.assertCountEqual(
            response.context["form"]["tags"].value(), [str(current_tag.pk), str(new_tag.pk)]
        )
        task.refresh_from_db()
        self.assertEqual(task.name, "Existing title")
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
        response = self.client.post(edit_url, {"action": "add-tag", "tag-name": "blocked-tag"})
        self.assertEqual(response.status_code, 404)
        self.assertFalse(Tag.objects.filter(name="blocked-tag").exists())
        self.assertEqual(self.client.post(reverse("task-complete", args=[task.pk])).status_code, 404)
        task.refresh_from_db()
        self.assertFalse(task.is_completed)

    def test_creator_assignee_and_staff_can_edit_and_complete_tasks(self):
        staff = Worker.objects.create_user(username="staff", is_staff=True)
        for user in (self.worker, self.colleague, staff):
            with self.subTest(user=user):
                task = self.add_task("Assigned task", self.worker, created_by=self.colleague)
                self.client.force_login(user)
                self.assertEqual(self.client.get(reverse("task-update", args=[task.pk])).status_code, 200)
                response = self.client.post(reverse("task-complete", args=[task.pk]))
                self.assertRedirects(response, reverse("task-detail", args=[task.pk]))
                task.refresh_from_db()
                self.assertTrue(task.is_completed)
