@echo off
REM Quick Partial Commit for Auriel AI Components

echo Auriel AI - Partial Commit Tool
echo ==============================
echo.

:detect
echo Detecting changed files...
git status --short
echo.

:menu
echo Which component do you want to commit?
echo.
echo 1. AI Orchestration
echo 2. Video Processing  
echo 3. Frontend (UI/Dashboard)
echo 4. Database/Migrations
echo 5. Docker/Infrastructure
echo 6. Specific Terminal (2,3,5,6,7)
echo 7. Custom selection
echo 8. View changes
echo 9. Exit
echo.
set /p choice="Select component (1-9): "

if %choice%==1 goto ai_orchestration
if %choice%==2 goto video_processing
if %choice%==3 goto frontend
if %choice%==4 goto database
if %choice%==5 goto docker
if %choice%==6 goto terminal
if %choice%==7 goto custom
if %choice%==8 goto view_changes
if %choice%==9 goto end

:ai_orchestration
echo.
echo Staging AI Orchestration files...
git add services/ai_orchestration/
git add config/ai_orchestration.yaml
git add scripts/deploy_ai_orchestration.py
git add scripts/test_ai_*.py
git status
echo.
set /p msg="Commit message [update(ai): changes]: "
if "%msg%"=="" set msg=update(ai): changes
git commit -m "%msg%"
goto push_option

:video_processing
echo.
echo Staging Video Processing files...
git add services/video_processing/
git add app/video_pipeline/
git add scripts/deploy_video_processing_production.py
git add scripts/test_video_*.py
git status
echo.
set /p msg="Commit message [update(video): changes]: "
if "%msg%"=="" set msg=update(video): changes
git commit -m "%msg%"
goto push_option

:frontend
echo.
echo Staging Frontend files...
git add app/frontend/
git add src/
git add components/
git add styles/
git add public/
git add next.config.*
git add package.json
git add pnpm-lock.yaml
git status
echo.
set /p msg="Commit message [update(frontend): changes]: "
if "%msg%"=="" set msg=update(frontend): changes
git commit -m "%msg%"
goto push_option

:database
echo.
echo Staging Database files...
git add sql/
git add migrations/
git add scripts/deploy-database-schema.sh
git add scripts/*database*.sql
git status
echo.
set /p msg="Commit message [update(db): changes]: "
if "%msg%"=="" set msg=update(db): changes
git commit -m "%msg%"
goto push_option

:docker
echo.
echo Staging Docker/Infrastructure files...
git add docker/
git add docker-compose*.yml
git add Dockerfile*
git add nginx/
git add .env.template
git status
echo.
set /p msg="Commit message [update(infra): changes]: "
if "%msg%"=="" set msg=update(infra): changes
git commit -m "%msg%"
goto push_option

:terminal
echo.
set /p term="Which terminal? (2,3,5,6,7): "
echo Staging Terminal %term% files...
git add services/terminal_%term%/
git add terminal_%term%_*.py
git add scripts/*terminal_%term%*
git status
echo.
set /p msg="Commit message [update(terminal-%term%): changes]: "
if "%msg%"=="" set msg=update(terminal-%term%): changes
git commit -m "%msg%"
goto push_option

:custom
echo.
echo Opening interactive git add...
git add -i
echo.
set /p msg="Commit message: "
git commit -m "%msg%"
goto push_option

:view_changes
echo.
git diff --stat
echo.
pause
goto menu

:push_option
echo.
echo Commit created successfully!
echo.
set /p push="Push to remote? (y/n): "
if /i "%push%"=="y" (
    echo.
    echo Current branch:
    git branch --show-current
    echo.
    set /p branch="Push to branch [current]: "
    if "%branch%"=="" (
        git push origin HEAD
    ) else (
        git push origin HEAD:%branch%
    )
    echo.
    echo === Deployment Instructions for Friend ===
    echo.
    echo Your friend can now:
    echo 1. Fetch: git fetch origin
    echo 2. Review: git log origin/%branch% --oneline
    echo 3. Deploy: git checkout origin/%branch% -- [component-path]
    echo.
)
pause
goto menu

:end
echo.
echo Goodbye!
