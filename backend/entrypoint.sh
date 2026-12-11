#!/usr/bin/env sh
set -eu

echo "[CementIQ] Validating backend configuration..."
python -c "from app.core.config import get_settings; get_settings()"

echo "[CementIQ] Running database migrations..."
alembic upgrade head

if [ ! -f "${ML_MODEL_DIR:-/app/ml/models}/failure_predictor_pipeline.joblib" ]; then
  case "${ENVIRONMENT:-development}" in
    development|test)
      echo "[CementIQ] Training ML models (artifacts not found)..."
      python /app/scripts/train_model.py
      ;;
    *)
      echo "[CementIQ] Required pre-trained ML model artifact is missing." >&2
      exit 1
      ;;
  esac
fi

case "${ENVIRONMENT:-development}" in
  development|test)
    echo "[CementIQ] Seeding demo data (idempotent)..."
    python /app/scripts/seed_database.py
    ;;
  *)
    echo "[CementIQ] Skipping synthetic demo seeding for ENVIRONMENT=${ENVIRONMENT}."
    ;;
esac

echo "[CementIQ] Starting FastAPI server..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000

