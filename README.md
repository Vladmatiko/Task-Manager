# Task Manager

A Django workspace for assigning project tasks and tracking their progress.

![All tasks](docs/screenshots/02-all-tasks.png)

## Run locally

Create a virtual environment and install the dependency.

```powershell
$env:DJANGO_SECRET_KEY = python -c "import secrets; print(secrets.token_urlsafe(50))"
$env:DJANGO_DEBUG = "1"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver 8001
```

On macOS or Linux:

```bash
export DJANGO_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(50))')"
export DJANGO_DEBUG=1
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 8001
```

Keep the same local secret when reusing an existing session. Set
`DJANGO_ALLOWED_HOSTS` to a comma-separated host list for deployments and
keep `DJANGO_DEBUG` disabled outside local development.

Open [the workspace](http://127.0.0.1:8001/) and sign in. Use **New task** to create a task, assign workers, and choose a type. **My tasks** shows your open and completed assignments. Both task lists have search. The home dashboard shows workspace totals and visits in the current session.

Use [Django Admin](http://127.0.0.1:8001/admin/) to create workers, projects, and teams. The workspace also has directories for workers, positions, and task types. A superuser can add a new task type directly in the new task form. Signed-in workers can add tags while creating or editing a task.

## Tests

Run `python manage.py test tasks`. The suite covers login, assignment, search, completion, permissions, and project and team links.

For linting, install `requirements-dev.txt` and run `python -m flake8 .`.

## Database

The [editable draw.io diagram](docs/database.drawio) and its [PNG preview](docs/database.png) show task creators, projects, teams, tags, and assignments.

## Screenshots

| Page | Screenshot |
| --- | --- |
| Sign in | [Open](docs/screenshots/01-sign-in.png) |
| All tasks | [Open](docs/screenshots/02-all-tasks.png) |
| My tasks | [Open](docs/screenshots/03-my-tasks.png) |
| New task | [Open](docs/screenshots/04-create-task.png) |
| Task details | [Open](docs/screenshots/05-task-detail.png) |
| Edit task | [Open](docs/screenshots/06-edit-task.png) |
| Projects | [Open](docs/screenshots/07-projects.png) |
| Project details | [Open](docs/screenshots/08-project-detail.png) |
| Teams | [Open](docs/screenshots/09-teams.png) |
