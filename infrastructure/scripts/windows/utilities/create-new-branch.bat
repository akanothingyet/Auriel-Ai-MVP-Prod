@echo off
echo ========================================
echo Create New Branch and Push to GitHub
echo ========================================
echo.
echo This will create a NEW branch with your current files
echo Nothing will be pulled or downloaded
echo.

REM Get current branch for reference
for /f "tokens=* USEBACKQ" %%F IN (`git branch --show-current`) DO (
    SET current_branch=%%F
)
echo Currently on branch: %current_branch%
echo.

REM Get new branch name
set /p branch_name="Enter name for your new branch: "
if "%branch_name%"=="" (
    echo Branch name cannot be empty!
    pause
    exit /b
)

REM Check if branch already exists
git show-ref --verify --quiet refs/heads/%branch_name%
if %errorlevel% equ 0 (
    echo.
    echo WARNING: Branch '%branch_name%' already exists locally!
    set /p overwrite="Do you want to delete and recreate it? (y/n): "
    if /i "%overwrite%"=="y" (
        git branch -D %branch_name%
    ) else (
        echo Cancelled.
        pause
        exit /b
    )
)

REM Create new branch
echo.
echo Creating new branch '%branch_name%'...
git checkout -b %branch_name%
echo.

REM Show status
echo Your files to be committed:
echo ----------------------------------------
git status --short
echo ----------------------------------------
echo.

REM Confirm
set /p continue="Commit all these files to '%branch_name%'? (y/n): "
if /i not "%continue%"=="y" (
    echo Cancelled. Switching back to %current_branch%...
    git checkout %current_branch%
    pause
    exit /b
)

REM Stage all files
echo.
echo Staging all files...
git add .
echo Done!
echo.

REM Get commit message
set /p commit_msg="Enter commit message: "
if "%commit_msg%"=="" (
    set commit_msg=Initial commit to %branch_name%
)

REM Commit
echo.
echo Committing...
git commit -m "%commit_msg%"
echo.

REM Push to GitHub
echo ========================================
echo Ready to push to GitHub
echo This will create a new branch: %branch_name%
echo ========================================
echo.
set /p push="Push to GitHub? (y/n): "
if /i "%push%"=="y" (
    echo.
    echo Pushing to origin/%branch_name%...
    git push -u origin %branch_name%
    echo.
    echo ========================================
    echo SUCCESS! Your new branch is on GitHub!
    echo ========================================
    echo.
    echo View it at:
    echo https://github.com/akanothingyet/auriel-ai-mvp/tree/%branch_name%
    echo.
    echo You're now on branch: %branch_name%
) else (
    echo.
    echo Changes committed locally to %branch_name%
    echo To push later: git push -u origin %branch_name%
)

echo.
pause
