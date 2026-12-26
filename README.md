<div align="center">
  <img src="app/static/logo.svg" width="88" alt="eClass AI logo">
  <h1>eClass AI</h1>
  <p><strong>A smarter way to learn, one course at a time.</strong></p>
  <p>Software Engineering Laboratory · Track B · Academic Prototype</p>
  <p>
    <a href="https://eclass-ai-lab-production.up.railway.app/">Live demo</a> ·
    <a href="https://eclass-ai-lab-production.up.railway.app/docs">API documentation</a> ·
    <a href="https://eclassaisel.atlassian.net/jira/software/projects/SOF/summary">Jira project</a> ·
    <a href="https://github.com/deemawazwaz/eclass-ai-lab/pull/1">Development PR</a>
  </p>
</div>

## About the project

eClass AI is a course-specific learning assistant built as a software engineering laboratory prototype. It brings course materials, source-based AI assistance, practice quizzes and academic updates into one bilingual workspace.

The goal is to help students study from instructor-approved materials while giving instructors a straightforward way to manage those materials and view quiz performance. It is a standalone prototype, not an official PPU service or an integration with the university's eClass platform.

## Features

| Student workspace | Instructor workspace |
| --- | --- |
| Browse enrolled courses and materials | View assigned courses |
| Ask course-specific questions and revisit saved conversations | Manage approved learning material |
| Review sources and take MCQ practice quizzes | View quiz performance reports |
| See instructor office hours and location | Maintain course content |

Both workspaces include:

- English and Arabic interfaces with right-to-left layout.
- Light, dark and system themes, with preferences saved in the browser.
- Course-scoped announcements and an academic calendar.
- Responsive dashboards, personalized greetings and course navigation.

A separate administrator role is supported. Announcements and calendar events are read-only sample content in this laboratory version.

## Live demo

**[Open eClass AI](https://eclass-ai-lab-production.up.railway.app/)**

The Railway-hosted preview runs with PostgreSQL and has been verified with the student and instructor demo accounts. The demo student is enrolled in five courses across three fictional instructors; the primary demo instructor teaches four courses, including two outside the student's enrollments.

Sample names, office hours, course materials, announcements and calendar entries are fictional demonstration data. Hosted account credentials are shared privately.

## Technology stack

| Layer | Technology |
| --- | --- |
| Frontend | HTML, CSS, Vanilla JavaScript |
| Backend | Python, FastAPI, REST API |
| Data | SQLAlchemy ORM, SQLite (local) or PostgreSQL (Docker/cloud) |
| AI integration | Gemini API and course-source retrieval |
| Testing | Pytest, Ruff, Node.js syntax checks |
| Deployment | Docker, Railway, GitHub Actions |
| Project management | GitHub, Jira |

## Architecture

The application separates its presentation, business logic, data access and model-provider integration. The **Repository** pattern isolates persistence; the **Adapter** pattern isolates the external AI provider.

<p align="center">
  <img src="docs/diagrams/architecture.png" alt="eClass AI architecture diagram" width="780">
</p>

Key modules:

- <code>app/main.py</code> — API endpoints, authentication and frontend delivery.
- <code>app/assistant.py</code> — source retrieval and Gemini adapter.
- <code>app/repository.py</code> — course data access.
- <code>app/models.py</code> and <code>app/db.py</code> — data models and migrations.
- <code>app/seed.py</code> — synthetic demo data.
- <code>app/static/</code> — bilingual web interface.
- <code>tests/</code> — automated unit and integration tests.

Further diagrams: [Use cases](docs/diagrams/use-case.png) · [Class diagram](docs/diagrams/classes.png) · [ERD](docs/diagrams/erd.png) · [Chat sequence](docs/diagrams/sequence-chat.png) · [Quiz sequence](docs/diagrams/sequence-quiz.png).

## Getting started

**Prerequisites:** Python 3.12 recommended. Node.js is needed only for the JavaScript syntax check.

Clone the repository and check out the current preview branch:

~~~bash
git clone https://github.com/deemawazwaz/eclass-ai-lab.git
cd eclass-ai-lab
git checkout bootstrap/lab-prototype
python -m venv .venv
~~~

**Windows PowerShell**

~~~powershell
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
$env:DEMO_MODE="1"
python -m uvicorn app.main:app --reload
~~~

**macOS / Linux**

~~~bash
source .venv/bin/activate
pip install -r requirements-dev.txt
DEMO_MODE=1 python -m uvicorn app.main:app --reload
~~~

Visit [http://127.0.0.1:8000](http://127.0.0.1:8000) or [Swagger UI](http://127.0.0.1:8000/docs).

Local synthetic demo accounts:

| Role | Email |
| --- | --- |
| Student | student@example.test |
| Instructor | instructor@example.test |
| Administrator | admin@example.test |

Local-only default password: <code>LocalDemo!2026</code>. Never use local defaults on a public deployment.

### AI configuration

Set <code>GEMINI_API_KEY</code> in your environment or hosting provider's secret settings and choose an available <code>GEMINI_MODEL</code>. The adapter receives retrieved course excerpts, instructor guidance and the request text. If the key is missing or the provider is unavailable, the application displays clearly labelled source retrieval and extractive practice questions rather than claiming generated answers.

Use authorized teaching materials only. Do not commit API keys, hosted credentials or actual student data.

### Docker

Copy <code>.env.example</code> to <code>.env</code>, choose development-only credentials, and optionally configure Gemini.

~~~bash
docker compose up --build
~~~

The container uses PostgreSQL, versioned migrations and optional demo seeding. The database persists in a named volume.

## Testing and deployment

~~~bash
python -m ruff check app tests
node --check app/static/app.js
python -m pytest -q
~~~

The latest verified application revision has **22 passing automated tests**. Tests use isolated SQLite databases and an offline provider substitute. Separate hosted checks verified PostgreSQL, Gemini, both demo roles, Arabic/RTL, theme preferences, calendar navigation and quiz reporting.

- [Verified CI run #12](https://github.com/deemawazwaz/eclass-ai-lab/actions/runs/51934228149)
- [Live health endpoint](https://eclass-ai-lab-production.up.railway.app/health)
- [Live OpenAPI documentation](https://eclass-ai-lab-production.up.railway.app/docs)

The hosted demo deploys from the preview branch. The final, peer-reviewed main-branch deployment workflow is still pending. The [deployment guide](docs/DEPLOYMENT.md) describes the original Render workflow; the live preview uses Railway.

## Project workflow

The [Jira backlog](https://eclassaisel.atlassian.net/jira/software/projects/SOF/summary) tracks the laboratory's planned stories. The [delivery checklist](docs/DELIVERY_CHECKLIST.md) and [backlog CSV](docs/jira_backlog.csv) are supporting planning artifacts; their original status and test counts may differ from the latest verified preview.

This assistant-assisted bootstrap is available in [PR #1](https://github.com/deemawazwaz/eclass-ai-lab/pull/1). Individual team contributions and peer reviews are tracked separately through feature branches and pull requests. The main branch should be merged after genuine team review and deployment verification.

---
<div align="center">
  <sub>eClass AI · Software Engineering Laboratory · Academic demonstration</sub>
</div>
