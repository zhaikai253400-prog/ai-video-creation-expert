@echo off
rem Push the Git Flow long-lived branches and all tags to origin.
rem Authorization must be configured first (SSH key on GitHub, or HTTPS + PAT).
setlocal
cd /d "%~dp0.."

echo [*] Verifying GitHub access ...
git ls-remote --exit-code origin >nul 2>&1
if errorlevel 1 (
  echo [X] Cannot reach origin. Check network / GitHub authentication.
  echo     SSH key:  https://github.com/settings/keys
  echo     Or switch remote: git remote set-url origin https://github.com/zhaikai253400-prog/ai-video-creation-expert.git
  exit /b 1
)

git push -u origin main || goto :fail
git push -u origin develop || goto :fail
git push origin --tags || goto :fail
echo [+] Push done: main, develop and tags are on GitHub.
exit /b 0

:fail
echo [X] Push failed. Check your GitHub authentication and try again.
exit /b 1
