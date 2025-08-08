@echo off
echo ========================================
echo SAFE MVP Push - NO PULLING
echo ========================================
echo.
echo This script will ONLY push your local changes
echo It will NOT pull or download any files
echo.

REM Check current branch
for /f "tokens=* USEBACKQ" %%F IN (`git branch --show-current`) DO (
    SET current_branch=%%F
)

echo Current branch: %current_branch%
echo.

REM If not on mvp, create it locally without pulling
if not "%current_branch%"=="mvp" (
    echo Creating/switching to mvp branch locally...
    echo (This will NOT download anything)
    git checkout -b mvp
    echo.
)

REM Check status
echo Your local changes:
echo ----------------------------------------
git status --short
echo ----------------------------------------
echo.

REM Confirm
set /p continue="Push YOUR LOCAL FILES to GitHub mvp branch? (y/n): "
if /i not "%continue%"=="y" (
    echo Cancelled - no changes made.
    exit /b
)

REM Stage changes
echo.
echo Staging your local changes...
git add .
echo Done!
echo.

REM Get commit message
set /p commit_msg="Enter commit message: "
if "%commit_msg%"=="" (
    set commit_msg=Update mvp with local changes
)

REM Commit
echo.
echo Committing your local changes...
git commit -m "%commit_msg%"
echo.

REM Force push to ensure local overwrites remote
echo ========================================
echo IMPORTANT: Your local files will replace
echo whatever is on GitHub's mvp branch
echo ========================================
echo.
set /p force_push="Force push to overwrite remote mvp? (y/n): "
if /i "%force_push%"=="y" (
    echo.
    echo Force pushing your local files to GitHub...
    git push -f origin mvp
    echo.
    echo ========================================
    echo SUCCESS! Your local files are now on GitHub
    echo Nothing was pulled or downloaded
    echo ========================================
)

echo.
pause
