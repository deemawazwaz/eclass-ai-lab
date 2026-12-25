# eClass AI — Software Engineering Laboratory

An independent course-specific academic assistant prototype, based on the team's submitted Track B proposal. This laboratory version has three roles, instructor-managed approved course materials, source-based learning assistance and saved conversations, MCQ practice quizzes with feedback, and instructor reports. Direct integration into university eClass is **not implemented**.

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

Set `GEMINI_API_KEY` in your local environment or hosting provider's secret settings; never put it in source or paste it into chat. Set `GEMINI_MODEL` to a model available to your account. The provider adapter uses only retrieved course excerpts, instructor guidance and request text. Without a key or if the provider call fails, the app presents clearly labelled source retrieval and extractive practice questions, not generated explanations. The external API integration has not been live-tested because a key wasn't supplied. Use only authorized teaching content and avoid personal details in requests.

## Local container environment

Install Docker Desktop/Engine with Compose. Copy `.env.example` to `.env`, use a development-only password and configure the model key if available.

```bash
docker compose up --build
```

The web container uses PostgreSQL; startup runs migration 001 and optional demo seeding. The database is persisted in a named volume. The Docker configuration is prepared, not executed in the authoring environment.

## Tests

```bash
python -m ruff check app tests
node --check app/static/app.js
python -m pytest -q
```

The current verified result is 15 passing tests (7 unit, 8 API integration) using actual isolated SQLite databases and an offline provider substitute. This does not mean PostgreSQL, live Gemini or cloud deployment have been tested. The test suite also verifies frontend asset delivery and the published OpenAPI authentication metadata. Synthetic text PDF upload was tested; also verify a real authorized course PDF locally.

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
See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). Configure production database credentials, generated demo passwords if needed, provider key, and the GitHub Actions deploy-hook secret. Use the cloud platform's actual URL once deployed. Do not publish actual student data.
