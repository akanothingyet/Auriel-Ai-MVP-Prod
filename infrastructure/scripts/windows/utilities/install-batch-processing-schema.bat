@echo off
echo === Installing Batch Processing Schema ===
echo.

REM Check if Docker containers are running
echo Checking Docker containers...
docker ps --filter "name=auriel-postgres" --filter "status=running" --quiet > nul
if %errorlevel% neq 0 (
    echo ERROR: PostgreSQL container is not running
    echo Please start Docker containers first: docker-compose up -d
    exit /b 1
)

echo PostgreSQL container is running
echo.

REM Install the batch processing schema
echo Installing batch processing extensions...
docker exec auriel-postgres psql -U ${MINIO_ROOT_USER} -d auriel_ai_db -f /dev/stdin < directus\schema\phase2\03_batch_processing_extensions.sql
if %errorlevel% neq 0 (
    echo ERROR: Failed to install batch processing extensions
    exit /b 1
)

echo.
echo Running migration script...
docker exec auriel-postgres psql -U ${MINIO_ROOT_USER} -d auriel_ai_db -f /dev/stdin < directus\schema\phase2\04_batch_processing_migration.sql
if %errorlevel% neq 0 (
    echo ERROR: Failed to run migration script
    exit /b 1
)

echo.
echo === Verifying Installation ===
docker exec auriel-postgres psql -U ${MINIO_ROOT_USER} -d auriel_ai_db -c "SELECT * FROM verify_batch_processing_migration();"

echo.
echo === Installation Complete ===
echo New collections available in Directus:
echo - batch_processing_jobs
echo - video_processing_jobs  
echo - batch_progress_tracking
echo - batch_export_results
echo.
echo You can now restart Directus to see the new collections:
echo docker-compose restart directus
pause