@echo off
chcp 65001 >nul
setlocal EnableExtensions

:: Зупиняє сервер ретуші, якщо він працює (те саме робить кнопка «Зупинити сервер» у панелі).
pushd "%~dp0"
if not exist "server\.venv\Scripts\python.exe" (
    echo Програму ще не встановлено - зупиняти нічого.
    pause
    popd
    exit /b 0
)
"server\.venv\Scripts\python.exe" "server\setup_env.py" stop
timeout /t 2 /nobreak >nul
popd
exit /b 0
