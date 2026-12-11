# CementIQ Verification

This document records the verification commands and results for the current
development build. The operational data and ML predictions are synthetic
educational prototype data, not readings from a live cement plant.

## Repeatable checks

From the repository root:

```powershell
docker compose config --quiet
docker compose up --build -d
docker compose ps
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:8000/ready
```

Frontend checks:

```powershell
Set-Location frontend
npm test
npm run lint
npm run typecheck
npm run build
```

Backend tests and coverage, using the Compose backend environment:

```powershell
Set-Location ..
docker compose exec -T backend python -m pytest --cov=app --cov-report=term-missing -q
```

For manual UI checks, open `http://localhost:5173` and sign in with the
development account documented in the README.

## Results

- Frontend tests: **7 files, 9 tests passed**.
- Frontend ESLint: passed.
- Frontend TypeScript typecheck: passed.
- Frontend production build: passed; routes are split into lazy-loaded chunks.
- Backend: **21 tests passed**; aggregate statement coverage **90%**
  (1,928 of 2,135 statements).
- Docker Compose configuration validation: passed.
- `docker compose up --build -d`: rebuilt and started the frontend and backend;
  PostgreSQL and Redis retained their existing volumes. Backend, PostgreSQL,
  and Redis reported healthy; the frontend returned HTTP 200 on port 5173.
- `/health`: `healthy`; `/ready`: `ready`, with database, Redis, and ML model
  checks passing.

## Live authentication and identity checks

Using the running application and its configured development administrator
account:

- Login returned the profile name **Dhruv Alpesh Rathod** and role
  **Administrator**.
- `GET /api/v1/auth/me` returned the same name and role from the authenticated
  profile.
- PostgreSQL contains the Administrator record with that exact name.
- Refreshing tokens kept the same profile; logout revoked the access token;
  signing in again returned the same profile.
- Plant Manager, Maintenance Engineer, and Viewer role accounts remained
  present.
- In the browser, the dashboard header, profile dropdown, and Settings profile
  showed the API-backed name and Administrator role. Reloading preserved the
  profile and selected light theme; signing out and signing in again restored
  the same identity.
- The overview displayed API-backed KPIs, equipment, alerts, and a connected
  dashboard WebSocket. Equipment detail showed health, risk, temperature,
  vibration, RPM, power, 14-day energy, operating hours, sensor history, and
  maintenance history. Sensor Monitoring reported its WebSocket connected and
  displayed equipment telemetry.
- A repository-wide scan for the legacy administrator identity and related
  demo-admin labels returned no matches outside generated/build dependencies.

## Warnings and limitations

- Pytest emitted a scikit-learn `InconsistentVersionWarning`: the bundled
  serialized model was created with scikit-learn 1.9.0 and loaded with 1.9.1.
  Regenerate and validate the model artifact using the deployment's pinned
  scikit-learn version before production use.
- Starlette's test client emitted a deprecation warning about its current
  `httpx` integration.
- The application is an educational prototype using synthetic equipment,
  energy, production, alert, and sensor data. Its predictions are not validated
  industrial recommendations.
- No Figma integration or project design file was available; the implemented
  design tokens and [DESIGN_SYSTEM.md](./DESIGN_SYSTEM.md) are the current
  design reference.
