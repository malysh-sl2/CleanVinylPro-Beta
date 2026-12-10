@echo off
chcp 65001 >nul
setlocal EnableExtensions

if /i not "%~1"=="--no-elevate" (
    net session >nul 2>&1
    if errorlevel 1 (
        echo Запитуємо права Адміністратора для встановлення плагіна у Photoshop...
        powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList '--no-elevate' -Verb RunAs" >nul 2>&1
        if not errorlevel 1 exit /b 0
    )
)

pushd "%~dp0"

:: ---------------------------------------------------------------------------
:: 1. Шукаємо Python: 64-біт, версія 3.10 або новіша.
::    Спочатку папка з файлу python_path.txt (якщо ви його створили), далі
::    стандартні місця встановлення, команда py і змінна PATH.
::    Кожен знайдений python.exe перевіряється запуском.
:: ---------------------------------------------------------------------------
set "CPP_PY="
set "CPP_PYDIR="
if exist "python_path.txt" set /p CPP_PYDIR=<"python_path.txt"

if defined CPP_PYDIR call :try_python "%CPP_PYDIR%\python.exe"
for %%v in (312 313 311 310 314) do call :try_python "%LOCALAPPDATA%\Programs\Python\Python%%v\python.exe"
for %%v in (312 313 311 310 314) do call :try_python "%ProgramFiles%\Python%%v\python.exe"
for %%v in (312 313 311 310 314) do call :try_python "C:\Python%%v\python.exe"
if not defined CPP_PY for /f "delims=" %%p in ('py -3.12 -c "import sys; print(sys.executable)" 2^>nul') do call :try_python "%%p"
if not defined CPP_PY for /f "delims=" %%p in ('py -3 -c "import sys; print(sys.executable)" 2^>nul') do call :try_python "%%p"
if not defined CPP_PY for /f "delims=" %%p in ('where python 2^>nul') do call :try_python "%%p"
if not defined CPP_PY goto :no_python

:: ---------------------------------------------------------------------------
:: 2. Усе інше робить server\setup_env.py: середовище Python у папці server\.venv,
::    бібліотеки (близько 60 МБ, один раз), самоперевірка на пробному фото і
::    запуск сервера кнопкою з панелі Photoshop.
:: ---------------------------------------------------------------------------
"%CPP_PY%" "server\setup_env.py" install
if errorlevel 1 goto :setup_failed

:: ---------------------------------------------------------------------------
:: 3. Встановлення плагіна .ccx у Photoshop через Adobe UPIA
:: ---------------------------------------------------------------------------
echo.
echo ==============================================================
echo   Встановлення плагіна у Photoshop
echo ==============================================================
set "UPIA=C:\Program Files\Common Files\Adobe\Adobe Desktop Common\RemoteComponents\UPI\UnifiedPluginInstallerAgent\UnifiedPluginInstallerAgent.exe"
if not exist "%UPIA%" goto :no_upia
echo Знайдено Adobe Plugin Installer. Встановлюємо CleanPortraitPro.ccx...
"%UPIA%" /install "%~dp0CleanPortraitPro.ccx"
goto :finish

:no_upia
echo Автоматичний інсталятор Adobe не знайдено за стандартним шляхом.
echo Двічі клацніть файл CleanPortraitPro.ccx у цій папці і підтвердьте встановлення.

:finish
echo.
echo ==============================================================
echo   ГОТОВО.
echo   Перезапустіть Photoshop. Панель: меню Плагіни - Чистий Портрет Pro.
echo   Сервер запускається сам, коли в панелі натиснете кнопку.
echo ==============================================================
pause
popd
exit /b 0

:setup_failed
echo.
echo ==============================================================
echo   ВСТАНОВЛЕННЯ НЕ ЗАВЕРШЕНО - прочитайте повідомлення вище.
echo   Усе, що тут було написано, збережено у файлі server\install.log
echo ==============================================================
pause
popd
exit /b 1

:no_python
echo.
echo [ПОМИЛКА] Не знайдено 64-бітний Python версії 3.10 або новішої.
echo.
echo Що зробити:
echo   - якщо Python встановлено в незвичному місці: створіть у цій папці файл
echo     python_path.txt і впишіть у нього один рядок - папку, де лежить python.exe;
echo     потім запустіть install_windows.bat ще раз;
echo   - якщо Python не встановлено: https://www.python.org/downloads/  - версія 3.12.
pause
popd
exit /b 1

:: ---------------------------------------------------------------------------
:: Підпрограма: якщо Python ще не вибрано, а переданий файл існує і справді
:: запускається як 64-бітний Python 3.10 або новіший - запам'ятовує його у CPP_PY.
:: ---------------------------------------------------------------------------
:try_python
if defined CPP_PY goto :eof
if not exist "%~1" goto :eof
"%~1" -c "import sys; sys.exit(0 if sys.version_info[:2] >= (3, 10) and sys.maxsize > 2**32 else 1)" >nul 2>nul
if errorlevel 1 goto :eof
set "CPP_PY=%~1"
goto :eof
