@echo off
echo ========================================
echo Auriel AI MVP - Git Commit Helper
echo ========================================
echo.
echo Current branch: agents-only
echo Remote: https://github.com/akanothingyet/auriel-ai-mvp.git
echo.

REM Check git status
echo Checking current git status...
echo ----------------------------------------
git status --short
echo ----------------------------------------
echo.

REM Ask user if they want to continue
set /p continue="Do you want to stage all changes and commit? (y/n): "
if /i not "%continue%"=="y" (
    echo Commit cancelled.
    exit /b
)

REM Stage all changes
echo.
echo Staging all changes...
git add .
echo Done!
echo.

REM Get commit message
set /p commit_msg="Enter your commit message: "
if "%commit_msg%"=="" (
    set commit_msg=Update auriel-ai-mvp
)

REM Commit changes
echo.
echo Committing changes...
git commit -m "%commit_msg%"
echo.

REM Ask if user wants to push
set /p push_changes="Do you want to push to GitHub? (y/n): "
if /i "%push_changes%"=="y" (
    echo.
    echo Pushing to origin/agents-only...
    git push origin agents-only
    echo.
    echo ========================================
    echo Successfully pushed to GitHub!
    echo ========================================
) else (
    echo.
    echo Changes committed locally but not pushed.
    echo To push later, run: git push origin agents-only
)

echo.
pause
