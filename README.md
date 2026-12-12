# CementIQ — AI-Powered Cement Plant Intelligence & Predictive Maintenance Platform

> **DEMO / SYNTHETIC DATA NOTICE:** CementIQ is an educational industrial AI portfolio prototype. All equipment assets, sensor telemetry streams, energy records, production numbers, and maintenance alerts are synthetically generated. CementIQ is **not** connected to any live industrial facility or proprietary Adani Cement infrastructure.

---

## 1. Project Overview

**CementIQ** is an end-to-end industrial intelligence and predictive maintenance platform designed for cement manufacturing operations. It integrates a React + TypeScript industrial SaaS interface, a FastAPI + SQLAlchemy 2 + PostgreSQL + Redis backend, real-time WebSocket telemetry streams, an asynchronous sensor simulator, an Isolation Forest anomaly detector, and a multi-model machine learning failure risk pipeline.

## 2. Problem Statement

Unplanned downtime on critical cement plant machinery—such as rotary kilns, ball mills, raw mills, clinker coolers, and main drive motors—causes severe production losses, elevated specific energy consumption (kWh/tonne), and costly emergency repairs. Traditional threshold-only alarms often fire too late or overwhelm operators with false positives. CementIQ unifies real-time condition monitoring, machine learning failure risk scoring, anomaly detection, energy intensity analytics, and maintenance work order workflows into a single operational platform.

## 3. Key Features

- **Industrial Equipment Registry (`EQ-001` to `EQ-008`)**: Covers Rotary Kiln, Cement Ball Mill, Raw Mill, Clinker Cooler, Conveyor Belt, Industrial Motors, Separator, and Grinding System with live health scores, operating status (`Operational`, `Warning`, `Critical`, `Maintenance`, `Offline`), and historical telemetry charts.
- **AI Predictive Maintenance Pipeline**: Compares **Logistic Regression**, **Random Forest**, and **XGBoost** with class imbalance weighting and selects the winning model by **minimum missed-failure maintenance cost** (`5 * FN + 1 * FP`), plus per-prediction feature contribution explainability and **Isolation Forest** anomaly detection.
- **Configurable Sensor Simulator & WebSockets**: Start/stop simulated telemetry streams with configurable intervals, automated threshold + ML risk alerting, and live broadcasts over authenticated `/ws/sensors`, `/ws/alerts`, and `/ws/dashboard` WebSocket channels.
- **Industrial Analytics & Energy Intensity**: Tracks kWh consumption, clinker/cement production tonnes, energy intensity (`kWh / tonne`), and configurable CO2 estimates with explicit disclosure assumptions.
- **Maintenance Work Order Management**: Create, assign, schedule, track (`Open`, `Scheduled`, `In Progress`, `Completed`, `Cancelled`), and complete preventive/corrective orders with automatic equipment health updates.
- **Centralized Persistent Alerting**: Persists all alerts in PostgreSQL (never Redis alone), supports severity/status filtering, acknowledgement, and resolution workflows.
- **CSV Operational Reporting**: Downloadable filtered CSV reports for equipment, sensor history, predictions, alerts, maintenance orders, energy, and production.
- **JWT Authentication & RBAC**: Bcrypt password hashing, JWT access + rotating refresh tokens, Redis token revocation on logout, and 4 roles (`Administrator`, `Plant Manager`, `Maintenance Engineer`, `Viewer`).

## 4. Screenshots

> Place genuine captured screenshots of your running CementIQ instance inside `docs/screenshots/` and link them below before publishing to GitHub:
>
> 1. Start the backend and frontend locally (Sections 20–22).
> 2. Open `http://localhost:5173` in your browser and sign in with a demo account.
> 3. Capture PNG screenshots of the Overview Dashboard, Predictive Maintenance, Sensor Monitoring, and Equipment Detail pages, saving them to `docs/screenshots/`.
> 4. Uncomment or update the Markdown image links below:
>    - `![Overview Dashboard](docs/screenshots/overview.png)`
>    - `![Predictive Maintenance](docs/screenshots/predictive-maintenance.png)`
>    - `![Sensor Monitoring](docs/screenshots/sensor-monitoring.png)`

See [DESIGN_SYSTEM.md](./DESIGN_SYSTEM.md) for the visual language, semantic tokens, theme behavior, and page patterns.

## 5. Architecture Diagram

```mermaid
flowchart LR
    UI["React + Vite + TypeScript UI (Port 5173)"] -->|REST /api/v1| API["FastAPI Backend (Port 8000)"]
    UI -->|WebSockets /ws/*| WS["WS ConnectionManager"]
    API --> AUTH["JWT + RBAC Security"]
    API --> SVC["Domain Services"]
    SIM["Async Sensor Simulator"] --> SVC
    SVC --> ML["ML Pipeline (Random Forest + Isolation Forest)"]
    SVC --> DB[("PostgreSQL 16 (Primary Store)")]
    SVC --> REDIS[("Redis 7 (Cache, Revocation, PubSub)")]
    SIM --> WS
```

## 6. Technology Stack

- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Lucide React, Recharts, React Router, TanStack Query, Axios, React Hook Form, Zod, Vitest, ESLint, Prettier
- **Backend**: Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, PostgreSQL (`psycopg`), Redis (`redis.asyncio`), PyJWT, bcrypt, WebSockets
- **Machine Learning**: Scikit-learn, XGBoost, Pandas, NumPy, Joblib, Matplotlib, Seaborn
- **DevOps & Testing**: Docker, Docker Compose, Pytest, Vitest, GitHub-ready `.env.example`

## 7. Project Directory Structure

```text
CementIQ/
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── __tests__/
│   │   ├── assets/
│   │   ├── components/
│   │   │   ├── alerts/
│   │   │   ├── charts/
│   │   │   ├── dashboard/
│   │   │   ├── equipment/
│   │   │   ├── layout/
│   │   │   └── ui/
│   │   ├── context/
│   │   ├── hooks/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── types/
│   │   ├── utils/
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   └── .env.example
├── backend/
│   ├── alembic/
│   ├── app/
│   │   ├── api/routes/
│   │   ├── core/
│   │   ├── db/
│   │   ├── ml/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── simulator/
│   │   ├── utils/
│   │   ├── websocket/
│   │   └── main.py
│   ├── tests/
│   ├── Dockerfile
│   ├── entrypoint.sh
│   ├── requirements.txt
│   └── .env.example
├── ml/
│   ├── datasets/
│   ├── models/
│   ├── notebooks/
│   ├── src/
│   │   ├── evaluate.py
│   │   ├── feature_engineering.py
│   │   ├── predict.py
│   │   ├── preprocessing.py
│   │   └── train.py
│   └── README.md
├── scripts/
│   ├── generate_demo_data.py
│   ├── health_check.py
│   ├── seed_database.py
│   └── train_model.py
├── docker-compose.yml
├── Makefile
├── .env.example
├── .gitignore
└── README.md
```

## 8. System Requirements

- **OS**: Windows 10/11, macOS 13+, or Ubuntu 22.04+
- **RAM**: 4 GB minimum (8 GB recommended for Docker Compose)
- **Disk**: 2 GB free space

## 9. Installation Prerequisites

- **Option A (Recommended — Full Stack with PostgreSQL & Redis)**: Docker Desktop / Docker Engine + Docker Compose v2
- **Option B (Local Development without Docker)**:
  - Python 3.11+ (tested on Python 3.13)
  - Node.js 20+ and npm 10+
  - PostgreSQL 15+ and Redis 7+ (or standalone SQLite + in-memory cache fallback for quick local testing)

## 10. Environment Configuration

Copy the example environment files before starting:

**Windows PowerShell:**
```powershell
Copy-Item .env.example .env
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
```

**Linux / macOS:**
```bash
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

> **Important:** Change `JWT_SECRET_KEY`, `POSTGRES_PASSWORD`, and all `DEMO_*_PASSWORD` variables before any non-local deployment.
> `ENVIRONMENT=production` also rejects development defaults, disables synthetic demo seeding, and requires a pre-trained model artifact.

## 11. Docker Setup (One-Command Startup)

Ensure Docker Desktop / Docker Engine is running, then execute from the repository root:

**DOCKER START:**
```bash
docker compose up --build -d
docker compose ps
```

**DOCKER STOP:**
```bash
docker compose down
```

**DOCKER STOP AND REMOVE VOLUMES:**
```bash
docker compose down -v
```

> **Warning:** `docker compose down -v` permanently deletes the local PostgreSQL (`postgres_data`) and Redis (`redis_data`) Docker volumes, erasing all stored records and returning the database to a clean slate on the next startup.

In `development` and `test`, the backend validates its configuration, runs `alembic upgrade head`, trains the ML model if missing, seeds demo records idempotently, and starts `uvicorn` after PostgreSQL and Redis pass their health checks. In `production`, startup requires explicit non-development settings and an existing trained model, and skips synthetic demo seeding.

## 12. Local Frontend Setup

```bash
cd frontend
npm install
```

## 13. Local Backend Setup

**Windows PowerShell:**
```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

**Linux / macOS:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 14. PostgreSQL Setup (Non-Docker Local)

Create a local database and user matching your `backend/.env` `DATABASE_URL`:

```sql
CREATE USER cementiq_user WITH PASSWORD 'cementiq_dev_password_change_me';
CREATE DATABASE cementiq OWNER cementiq_user;
```

Then set `DATABASE_URL=postgresql+psycopg://cementiq_user:cementiq_dev_password_change_me@localhost:5432/cementiq` in `backend/.env`.  
*(For quick local evaluation without PostgreSQL installed, `backend/.env.example` defaults to `sqlite+pysqlite:///./cementiq_local.db`.)*

## 15. Redis Setup (Non-Docker Local)

Start a local Redis server on port `6379` and set:
- `REDIS_URL=redis://localhost:6379/0`
- `USE_INMEMORY_REDIS_FALLBACK=false`

*(For standalone local testing without Redis installed, keep `REDIS_URL=memory://` and `USE_INMEMORY_REDIS_FALLBACK=true` in `backend/.env`.)*

## 16. Database Migration Commands

From `backend/` (with virtual environment activated):

```bash
alembic upgrade head
```

## 17. Database Seeding Commands

The canonical seed entrypoint is `scripts/seed_database.py` in the repository root (there is no separate `backend/scripts/seed_database.py`). Docker runs this same script during development/test startup. Run it from the repository root:

**Windows PowerShell:**
```powershell
.\backend\.venv\Scripts\python.exe scripts\seed_database.py
```

**Linux / macOS:**
```bash
./backend/.venv/bin/python scripts/seed_database.py
```

## 18. ML Model Training Commands

Generate dataset, train Logistic Regression + Random Forest + XGBoost + Isolation Forest, and generate evaluation plots (with the backend virtual environment activated):

**Windows PowerShell:**
```powershell
.\backend\.venv\Scripts\python.exe scripts\train_model.py
```

**Linux / macOS:**
```bash
./backend/.venv/bin/python scripts/train_model.py
```

## 19. Starting the Sensor Simulator

Once logged in:
- **Via UI**: Navigate to **Sensor Monitoring** -> set interval (seconds) -> click **Start** (or **Stop**).
- **Via API**: `POST /api/v1/simulator/start` with `{"interval_seconds": 5}` and Bearer token (`POST /api/v1/simulator/stop` to stop).

## 20. Starting the Frontend

```bash
cd frontend
npm install
npm run dev
```

## 21. Starting the Backend

**Windows PowerShell:**
```powershell
cd backend
.venv\Scripts\activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Linux / macOS:**
```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 22. Starting All Services Together

- **With Docker**: `docker compose up --build -d`
- **Without Docker**: Run Section 21 (Backend) in Terminal 1 and Section 20 (Frontend) in Terminal 2 after running migrations, model training, and seeding (Sections 16–18).

## 23. Application URLs

| Service | URL |
|---|---|
| Frontend UI | `http://localhost:5173` |
| Backend API Base | `http://localhost:8000/api/v1` |
| Swagger / OpenAPI Docs | `http://localhost:8000/docs` |
| ReDoc API Docs | `http://localhost:8000/redoc` |
| Health / Readiness | `http://localhost:8000/health` & `http://localhost:8000/ready` |
| WebSocket Streams | `ws://localhost:8000/ws/sensors`, `/ws/alerts`, `/ws/dashboard` |

## 24. API Documentation

Interactive OpenAPI documentation is automatically served at `http://localhost:8000/docs`. Major endpoints:
- `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`
- `GET /api/v1/dashboard/overview`, `GET /api/v1/dashboard/analytics`
- `GET/POST /api/v1/equipment`, `GET/PATCH/DELETE /api/v1/equipment/{id}`
- `GET /api/v1/sensors/latest`, `GET /api/v1/sensors/history/{equipment_id}`, `POST /api/v1/sensors/readings`
- `POST /api/v1/predictions/predict`, `POST /api/v1/predictions/batch`, `GET /api/v1/predictions/history`, `GET /api/v1/predictions/model-metrics`
- `GET /api/v1/alerts`, `PATCH /api/v1/alerts/{id}/acknowledge`, `PATCH /api/v1/alerts/{id}/resolve`
- `GET/POST /api/v1/maintenance`, `PATCH /api/v1/maintenance/{id}`, `GET /api/v1/maintenance/history/{equipment_id}`
- `GET /api/v1/analytics/energy`, `GET /api/v1/analytics/production`, `GET /api/v1/analytics/efficiency`
- `GET /api/v1/reports/export?report_type=...`
- `POST /api/v1/simulator/start`, `POST /api/v1/simulator/stop`, `GET /api/v1/simulator/status`

## 25. Demo Account Instructions

Development demo accounts seeded by `scripts/seed_database.py`. The login page displays the email, password, role, and access level for active seeded accounts whose password matches the configured demo password. Use the full email address; all four accounts use the `@cementiq.example.com` email suffix:

| Account role | Access level | Display Name | Email | Initial password |
|---|---|---|---|---|
| Administrator | Full access to all 9 permissions, including equipment deletion | Dhruv Alpesh Rathod | `admin@cementiq.example.com` | `CementIQ!Admin2026` |
| Plant Manager | Full access to all 9 permissions, including equipment deletion | Priya Sharma (Demo Manager) | `manager@cementiq.example.com` | `CementIQ!Manager2026` |
| Maintenance Engineer | Operational access to 8 permissions; cannot delete equipment | Rohan Mehta (Demo Engineer) | `engineer@cementiq.example.com` | `CementIQ!Engineer2026` |
| Viewer | Read-only access to equipment and sensor data | Neha Iyer (Demo Viewer) | `viewer@cementiq.example.com` | `CementIQ!Viewer2026` |

> **Security Note:** These credentials are strictly for local development and evaluation. Change all passwords and JWT secrets before any shared or production deployment.
>
> Docker Compose environment variables or a root `.env` file can override these defaults. The table shows each account's initial password. Seeding creates missing demo users but deliberately does not reset existing users' passwords, so a persistent `postgres_data` volume keeps any previously set password after restarts. Keep the `DEMO_*` settings at their documented defaults when creating accounts that should use the table credentials.

## 26. Test Commands

**Backend & ML Test Suite (Pytest):**
```bash
cd backend
pytest -v
```

**Frontend Unit & UI Tests (Vitest) + Lint:**
```bash
cd frontend
npm test
npm run typecheck
npm run lint
npm run build
```

For coverage reporting, end-to-end scenarios, and the current verification matrix, see [TESTING.md](./TESTING.md).

**Health Check Script:**
```bash
python scripts/health_check.py http://localhost:8000
```

## 27. Troubleshooting

- Check backend readiness: `python scripts/health_check.py http://localhost:8000`
- Inspect Docker logs: `docker compose logs -f backend`
- Ensure `ml/models/failure_predictor_pipeline.joblib` exists by running `python scripts/train_model.py`.

## 28. Common Errors and Solutions

1. **401 Unauthorized on WebSocket or API calls**: Ensure you signed in and `localStorage` holds a valid JWT token; refresh tokens automatically rotate via Axios interceptors.
2. **Database connection refused on port 5432**: Start PostgreSQL (`docker compose up postgres -d`) or switch `backend/.env` to `sqlite+pysqlite:///./cementiq_local.db` for standalone local testing.
3. **CORS error in browser**: Verify `CORS_ORIGINS` in `backend/.env` includes `http://localhost:5173`.
4. **Windows Application Control blocking `.venv` `.pyd` files**: If Windows Smart App Control blocks newly downloaded wheels inside `.venv`, build the venv with `python -m venv --system-site-packages .venv` and install pure-Python SQLAlchemy (`pip install --no-binary=sqlalchemy "sqlalchemy>=2.0.36,<2.1"`).

## 29. ML Model Evaluation Methodology

- **Split**: Stratified 80/20 train/test split (`10,000` samples, `random_state=42`).
- **Imbalance Handling**: `class_weight="balanced"` (Logistic Regression, Random Forest) and `scale_pos_weight` (XGBoost).
- **Selection Criterion**: Minimum expected maintenance cost (`5 * False Negatives + 1 * False Positives`) with F2-score and PR-AUC tie-breaking—prioritizing catching equipment failures over raw accuracy.
- **Measured Test Set Results (`v1.0.0`)**:
  - **Logistic Regression**: Accuracy `0.829`, Precision `0.1303`, Recall `0.7656`, F1 `0.2227`, ROC-AUC `0.8556`, PR-AUC `0.4384`, Expected Cost `402`
  - **Random Forest (Selected)**: Accuracy `0.975`, Precision `0.675`, Recall `0.4219`, F1 `0.5192`, ROC-AUC `0.8491`, PR-AUC `0.5121`, Expected Cost `198`
  - **XGBoost**: Accuracy `0.963`, Precision `0.4306`, Recall `0.4844`, F1 `0.4559`, ROC-AUC `0.8548`, PR-AUC `0.5128`, Expected Cost `206`

## 30. Dataset Sources and Attribution

The training dataset (`ml/datasets/cement_predictive_maintenance.csv`) is a documented synthetic educational dataset inspired by the physical failure dynamics of the **UCI AI4I 2020 Predictive Maintenance Dataset** (Matzka, 2020), extended with synthetic cement-plant equipment categories, vibration, operating hours, and electrical power profiles.

## 31. Data Limitations

- Synthetic distributions do not capture site-specific kiln refractory wear, raw meal chemistry variability, or ambient weather cycles of a real cement plant.
- Emissions calculations apply a configurable factor (`EMISSION_FACTOR_KG_CO2_PER_KWH=0.72`) to simulated kWh and are **not** verified Scope 1/2 greenhouse gas audits.

## 32. Security Considerations

- Passwords are salted and hashed with `bcrypt`.
- Short-lived JWT access tokens + rotating refresh tokens with JTI revocation in Redis.
- Role-based access control enforced on all mutating endpoints and authenticated WebSocket streams.
- WebSocket credentials are sent in the first authenticated frame rather than a URL query string.
- CSV exports escape spreadsheet formula cells.
- Production configuration rejects development JWT/database/demo-password defaults and in-memory Redis fallback; synthetic seeding is development/test-only.
- Deployment secrets should be supplied through environment variables; development defaults are not accepted in production and must not be used for shared deployments.

## 33. Future Improvements

- Direct OPC-UA / MQTT edge historian ingestion adapters for real industrial PLCs.
- SHAP TreeExplainer integration for exact Shapley value explanations on individual predictions.
- Automated hyperparameter tuning and drift-triggered retraining pipelines (MLflow / Prefect).

## 34. Project Disclaimer

CementIQ is an independent educational and portfolio demonstration prototype. It makes **no claim** of integration with Adani Cement or any proprietary industrial control system. ML failure probabilities are risk estimates for maintenance prioritization—not guaranteed failure dates—and require domain validation before production deployment.

