@echo off
cd /d "%~dp0"
python app\retouchone.py %*
if errorlevel 1 (
  echo.
  echo Помилка запуску. Перевір:  pip install -r requirements.txt
  pause
)
