#!/bin/bash
# MLflow Installation and Startup Script for Auriel AI

set -e

echo "Installing MLflow and dependencies..."

# Install MLflow and required packages
pip install --no-cache-dir \
    mlflow==2.8.1 \
    psycopg2-binary==2.9.7 \
    boto3==1.34.0 \
    scikit-learn==1.3.2 \
    numpy==1.24.3 \
    pandas==2.0.3

echo "MLflow installation completed"

# Wait for database to be ready
echo "Waiting for database connection..."
until python -c "
import psycopg2
import os
import time
try:
    conn = psycopg2.connect(
        host='pgbouncer',
        port=6432,
        database='auriel_ai_db',
        user='postgres',
        password=os.environ['POSTGRES_PASSWORD']
    )
    conn.close()
    print('Database connection successful')
except Exception as e:
    print(f'Database connection failed: {e}')
    time.sleep(5)
    exit(1)
"; do
    echo "Waiting for database..."
    sleep 5
done

# Initialize MLflow database tables
echo "Initializing MLflow database..."
mlflow db upgrade ${MLFLOW_BACKEND_STORE_URI}

# Create artifacts directory
mkdir -p /mlflow/artifacts
chmod 755 /mlflow/artifacts

echo "Starting MLflow server..."
exec mlflow server \
    --backend-store-uri "${MLFLOW_BACKEND_STORE_URI}" \
    --default-artifact-root "${MLFLOW_DEFAULT_ARTIFACT_ROOT}" \
    --host "${MLFLOW_SERVER_HOST}" \
    --port "${MLFLOW_SERVER_PORT}" \
    --gunicorn-opts "--timeout 120 --keep-alive 2 --max-requests 1000"