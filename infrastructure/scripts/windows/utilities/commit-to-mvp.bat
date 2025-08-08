@echo off
echo ========================================
echo Committing to MVP Branch
echo ========================================
echo.

REM Check current branch
for /f "tokens=* USEBACKQ" %%F IN (`git branch --show-current`) DO (
    SET current_branch=%%F
)

echo Current branch: %current_branch%
echo.

REM If not on mvp, switch to it
if not "%current_branch%"=="mvp" (
    echo Switching to mvp branch...
    git checkout mvp
    if errorlevel 1 (
        echo mvp branch not found locally, creating from origin...
        git checkout -b mvp origin/mvp
    )
    echo.
)

REM Check status
echo Checking git status...
echo ----------------------------------------
git status --short
echo ----------------------------------------
echo.

REM Ask to continue
set /p continue="Stage all changes and commit to mvp branch? (y/n): "
if /i not "%continue%"=="y" (
    echo Commit cancelled.
    exit /b
)

REM Stage changes
echo.
echo Staging all changes...
git add .
echo Done!
echo.

REM Get commit message
set /p commit_msg="Enter commit message: "
if "%commit_msg%"=="" (
    set commit_msg=Update mvp branch
)

REM Commit
echo.
echo Committing...
git commit -m "%commit_msg%"
echo.

REM Push
set /p push_changes="Push to GitHub mvp branch? (y/n): "
if /i "%push_changes%"=="y" (
    echo.
    echo Pushing to origin/mvp...
    git push origin mvp
    echo.
    echo ========================================
    echo Successfully pushed to mvp branch!
    echo ========================================
)

echo.
pause
