@echo off
REM Claude Git Helper for Windows

echo Claude Git Helper - Quick Commands
echo ==================================
echo.

:menu
echo 1. Start new Claude session (pull + branch)
echo 2. Review Claude changes
echo 3. Commit and push changes
echo 4. Open Git Helper (interactive)
echo 5. Exit
echo.
set /p choice="Select option: "

if %choice%==1 goto start_session
if %choice%==2 goto review
if %choice%==3 goto commit_push
if %choice%==4 goto interactive
if %choice%==5 goto end

:start_session
echo.
echo Pulling latest changes...
git pull origin main
echo.
echo Creating new work branch...
git checkout -b claude-work-%date:~-4%%date:~3,2%%date:~0,2%-%time:~0,2%%time:~3,2%%time:~6,2%
echo.
echo Ready to work with Claude!
pause
goto menu

:review
echo.
echo === Current Status ===
git status --short
echo.
echo === Recent Changes ===
git diff --stat
echo.
pause
goto menu

:commit_push
echo.
set /p msg="Enter commit message: "
git add -A
git commit -m "%msg%"
git push origin HEAD
echo.
echo Changes pushed! Create a PR on GitHub.
pause
goto menu

:interactive
python .claude\git_helper.py
goto menu

:end
