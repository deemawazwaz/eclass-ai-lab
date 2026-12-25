# Deployment guide (Render + GitHub Actions)

1. Create an empty public GitHub repository if required by the course. Add collaborators. Check the project has no .env, real passwords, private PDFs or personal student data before pushing.
2. In Render, create a PostgreSQL database and copy the **internal database URL** into the web service's private environment variable DATABASE_URL.
3. Create a Docker Web Service from your GitHub repository. Use the root Dockerfile; set health check path /health and configure these environment variables:
   - APP_ENV=production
   - DATABASE_URL: internal connection string
   - ADMIN_PASSWORD: a new strong password (do not put it in the repository)
   - DEMO_MODE=1 for a demonstration with synthetic data only, otherwise 0.
   - DEMO_PASSWORD: a separate strong password for demo student/instructor accounts; no known password is seeded in production.
   - GEMINI_API_KEY: your authorized API key, optional for source-retrieval mode.
   - GEMINI_MODEL: the model available to your account.
   The image listens on PORT (Render sets it) or 8000. Startup automatically creates the schema and seeds optional demo accounts.
4. Deploy and verify the actual HTTPS URL, /health and /docs. Log in as the seeded administrator and, if demo mode is on, the sample student and instructor. Use the new passwords you configured, not local defaults.
5. In the Render web service settings, copy the secret Deploy Hook URL. In GitHub Settings → Secrets and variables → Actions, add repository secret RENDER_DEPLOY_HOOK. Do not paste it into issue descriptions or docs. Disable automatic deploys in Render if you want only CI-approved merges to trigger deployments.
6. Configure branch protection (where available) or enforce peer-reviewed PRs manually. On PRs to main, ci.yml runs lint, tests and a production image build. On push to main after a successful test job, the deploy job triggers the Render hook. If the secret is missing, that deployment job deliberately fails rather than claiming success.
7. Capture truthful evidence: passing CI workflow link, Render deployment status and live URL, Swagger URL, an authorized student quiz, teacher report and Jira board.
8. Verify both roles and revoke demo access after grading if needed.

Docker, PostgreSQL, live Gemini calls, cloud deployment and CI execution must still be verified on your machines/accounts. Configuration files alone are not proof of completed deployment.

Official references:
- https://render.com/docs/docker
- https://render.com/docs/web-services
- https://render.com/docs/deploy-hooks
- https://ai.google.dev/gemini-api/docs
