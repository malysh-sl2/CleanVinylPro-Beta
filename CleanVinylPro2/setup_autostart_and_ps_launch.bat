@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist "server\.venv\Scripts\python.exe" (
    echo [ПОМИЛКА] Спочатку запустіть install_windows.bat!
    pause
    exit /b 1
)

:: Назва файлу лишилася від старих версій. Разом із Windows сервер НЕ запускається:
:: цей файл налаштовує лише запуск кнопкою з панелі Photoshop - те саме, що робить
:: install_windows.bat.
echo Налаштування запуску сервера кнопкою з панелі Photoshop (cleanvinyl2://), без вікна.
echo Разом із Windows сервер не запускається.
echo.
"server\.venv\Scripts\python.exe" "server\setup_launcher.py"
echo.
echo Готово! Сервер запускається кнопкою в панелі Photoshop і там само зупиняється.
pause
