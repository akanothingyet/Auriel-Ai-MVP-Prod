@echo off
echo Fixing Observability Frontend...
echo ===============================
echo.

cd observability\dashboard\frontend

echo Removing old node_modules and package-lock.json...
if exist node_modules rmdir /s /q node_modules
if exist package-lock.json del package-lock.json

echo.
echo Installing dependencies with Tailwind CSS...
call npm install

echo.
echo Starting the frontend...
npm run dev
