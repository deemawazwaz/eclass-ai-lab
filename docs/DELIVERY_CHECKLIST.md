# Final submission checklist

## Already prepared locally
- Runnable application source, REST API, dynamic frontend, SQLAlchemy data model and initial migration.
- 14 automated tests passing in the development environment; Python lint and JavaScript syntax checks passing.
- Dockerfile and Compose configuration, Actions CI/CD workflow template, API docs generated at /docs.
- Consolidated report draft, diagrams and backlog import CSV.

## Required actions by the actual team
- [ ] Confirm any reduced scope with the instructor (standalone instead of direct eClass integration; MCQ prototype).
- [ ] Create/confirm public GitHub repo and Jira Scrum project, with all three collaborators.
- [ ] Confirm story estimates with team Planning Poker. Import backlog, assign actual accounts, group tickets into real sprints. Record real status and completed points only.
- [ ] Designate one spokesperson; do not pretend someone approved it.
- [ ] Each member uses their own GitHub identity and genuinely performs their own improvement, verification or code review through branches named with the actual Jira issue keys. Keep PRs, review evidence and commit history.
- [ ] Run local Docker on each teammate's machine. Verify real text PDF upload, browser flows, PostgreSQL persistence, cross-role authorization and (with provider key) model results.
- [ ] Create the Render service and configure private secrets. Run CI/CD; capture passing logs, deployment status and public URL. Check /docs.
- [ ] Replace outstanding evidence fields in the report with the actual links, sprint points and results. Never list unexecuted work as passed.
- [ ] Export the consolidated report (max 30 pages) after checking its final pagination.
- [ ] Prepare defense: explain Repository and Adapter with code locations; demonstrate student/instructor; explain testing, CI/CD and actual Jira history.

Proposed real work split for members to confirm (not logged as completed):
- Frontend owner: run the app, test mobile and desktop UI, improve navigation/loading/accessibility, update frontend and its tests, verify student workflow.
- Backend owner: review SQLAlchemy models/constraints and PDF upload, test real PostgreSQL and database persistence, improve model retrieval and safeguards, add integration tests.
- DevOps owner: verify Docker, deploy the service, configure CI/CD secret, test provider failure behavior and maintain deployment documentation.
All three: create feature branches after Jira keys exist, review a peer's pull request, verify what they personally contributed.
