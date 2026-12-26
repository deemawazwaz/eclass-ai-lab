# eClass AI — Software Engineering Laboratory

An independent course-specific academic assistant prototype, based on the team's submitted Track B proposal. This laboratory version has three roles, instructor-managed approved course materials, source-based learning assistance and saved conversations, MCQ practice quizzes with feedback, instructor reports, and a bilingual campus-style workspace with announcements and an academic calendar. Direct integration into university eClass is **not implemented**.

## Run locally (fastest)

Python 3.12 recommended. From the repository root:

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements-dev.txt
```

Set environment variables before running.

Windows PowerShell:
```powershell
$env:DEMO_MODE="1"
python -m uvicorn app.main:app --reload
```
macOS/Linux:
```bash
DEMO_MODE=1 python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. Local demonstrations use SQLite and sample data. Demo users: `student@example.test`, `instructor@example.test`, `admin@example.test`; the local-only default password is `LocalDemo!2026`. Do not use these credentials or actual university student data on a public deployment. Swagger: http://127.0.0.1:8000/docs.

## API model (optional but required to demonstrate generative AI)

Set `GEMINI_API_KEY` in your local environment or hosting provider's secret settings; never put it in source or paste it into chat. Set `GEMINI_MODEL` to a model available to your account. The provider adapter uses only retrieved course excerpts, instructor guidance and request text. Without a key or if the provider call fails, the app presents clearly labelled source retrieval and extractive practice questions, not generated explanations. The configured Gemini integration was verified on the hosted preview with synthetic course questions. Use only authorized teaching content and avoid personal details in requests.

## Local container environment

Install Docker Desktop/Engine with Compose. Copy `.env.example` to `.env`, use a development-only password and configure the model key if available.

```bash
docker compose up --build
```

The web container uses PostgreSQL; startup runs versioned migrations and optional demo seeding. The database is persisted in a named volume. The hosted Railway preview uses PostgreSQL.

## Tests

```bash
python -m ruff check app tests
node --check app/static/app.js
python -m pytest -q
```

Automated tests use isolated SQLite databases and an offline provider substitute. The hosted preview has been separately checked with PostgreSQL and Gemini. The test suite also verifies frontend asset delivery and the published OpenAPI authentication metadata. Synthetic text PDF upload was tested; also verify a real authorized course PDF locally.

## Workspace preferences and demo content

- The language selector switches the interface between English and Arabic, including right-to-left layout. Selected course material and user-generated content are displayed as provided.
- Light, dark, and system themes and language preferences are stored on the current browser. No account data is changed.
- Demo courses, instructor names and office-hour schedules, announcements and academic calendar events are sample data, not official PPU communications or actual deadlines. Student and instructor accounts intentionally have different course lists: the sample student is enrolled in five courses across several instructors; the demo instructor teaches four courses, two of which are not in the sample student’s enrollments. Course details expose only the assigned instructor's display profile and office-hour information, subject to course access. Announcements and calendar events are read-only in this prototype and scoped to courses the signed-in user may access.
- The hosted preview is at https://eclass-ai-lab-production.up.railway.app/.

## Architecture

- Frontend: HTML, CSS and browser JavaScript (live fetch calls)
- Presentation/API: FastAPI (`app/main.py`)
- Application/business logic: `app/assistant.py`, `app/security.py`
- Persistence: SQLAlchemy ORM and `CourseRepository` (`app/repository.py`)
- Provider Adapter: `GeminiAdapter` in `app/assistant.py`
- Database: SQLite quick start; PostgreSQL Docker/cloud
- Versioned migration: `app/db.py`; explicit example data: `app/seed.py`

## Team workflow

See [docs/DELIVERY_CHECKLIST.md](docs/DELIVERY_CHECKLIST.md) and [docs/jira_backlog.csv](docs/jira_backlog.csv). Import tickets into Jira after the team confirms estimates/ownership. Every teammate should perform their own assigned implementation/review, use their own GitHub account and record real commits. Do not manufacture contribution history, completed issues, review approvals, workflow logs or deployment evidence.

## Production
See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). Configure production database credentials, generated demo passwords if needed, provider key, and cloud deployment credentials. The preview deploys from the bootstrap branch; the final main-branch CD workflow needs genuine team review and verification. Do not publish actual student data.
