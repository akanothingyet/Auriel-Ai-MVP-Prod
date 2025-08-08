@echo off
echo ========================================
echo Fix Branch Name and Push
echo ========================================
echo.
echo Your branch has spaces which caused the push to fail.
echo Let's fix it by renaming to use hyphens.
echo.

REM Get current branch
for /f "tokens=* USEBACKQ" %%F IN (`git branch --show-current`) DO (
    SET current_branch=%%F
)

echo Current branch: %current_branch%
echo.

REM Create new branch name without spaces
set new_branch=auriel-mvp-2025-01-31

echo Will rename to: %new_branch%
echo.
set /p continue="Proceed with rename? (y/n): "
if /i not "%continue%"=="y" (
    echo Cancelled.
    pause
    exit /b
)

REM Rename branch
echo.
echo Renaming branch...
git branch -m "%new_branch%"

echo.
echo Branch renamed to: %new_branch%
echo.

REM Push to GitHub
echo Pushing to GitHub...
git push -u origin %new_branch%

if %errorlevel% equ 0 (
    echo.
    echo ========================================
    echo SUCCESS! Branch pushed to GitHub!
    echo ========================================
    echo.
    echo View at:
    echo https://github.com/akanothingyet/auriel-ai-mvp/tree/%new_branch%
) else (
    echo.
    echo Push failed. Please check your connection.
)

echo.
pause
