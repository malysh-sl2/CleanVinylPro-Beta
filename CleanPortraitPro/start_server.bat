@echo off
chcp 65001 >nul
setlocal EnableExtensions

:: Як запускається сервер ретуші:
::   подвійний клік по цьому файлу - сервер працює у цьому вікні, усе видно;
::   --quiet - без вікна: так його запускає кнопка в панелі Photoshop
::             (файл server\launch_server_quiet.vbs). Усе, що сервер написав би
::             у вікно, записується у файл server\server.log. Зупиняється він
::             кнопкою «Зупинити сервер» у панелі або сам - після 30 хвилин без роботи.
:: Права Адміністратора серверу не потрібні.
set "CPP_QUIET=0"
if /i "%~1"=="--quiet" set "CPP_QUIET=1"

pushd "%~dp0"

set "CPP_MSG=Програму ще не встановлено. Спочатку запустіть install_windows.bat."
if not exist "server\.venv\Scripts\python.exe" goto :start_failed

set "CPP_MSG=Середовище Python не запускається - схоже, Python перенесли або видалили. Запустіть install_windows.bat ще раз."
"server\.venv\Scripts\python.exe" -c "import sys" >nul 2>nul
if errorlevel 1 goto :start_failed

:: Чи сервер уже працює? 0 - так, цієї самої версії; 1 - ні; 3 - порт зайняла інша програма.
:: (Сервер іншої версії цієї програми при цьому зупиняється сам.)
"server\.venv\Scripts\python.exe" "server\setup_env.py" status
set "CPP_ST=%errorlevel%"
if "%CPP_ST%"=="0" goto :already_running
set "CPP_MSG=Порт 18760 зайнятий іншою програмою. Закрийте її або перезавантажте комп'ютер."
if "%CPP_ST%"=="3" goto :start_failed

if "%CPP_QUIET%"=="1" goto :run_quiet

"server\.venv\Scripts\python.exe" "server\server.py"
if errorlevel 1 (
    echo.
    echo [ПОМИЛКА] Сервер завершився з помилкою. Перегляньте повідомлення вище.
)
pause
popd
exit /b 0

:run_quiet
"server\.venv\Scripts\python.exe" "server\server.py" --quiet
popd
exit 0

:already_running
if "%CPP_QUIET%"=="1" (
    popd
    exit 0
)
echo [OK] Сервер «Чистий Портрет Pro» уже працює: http://127.0.0.1:18760
timeout /t 2 /nobreak >nul
popd
exit /b 0

:: Запуск не вдався. У вікні причину видно одразу; без вікна вона записується в журнал,
:: а панель у Photoshop сама скаже, що сервер не відповів.
:start_failed
if "%CPP_QUIET%"=="1" goto :start_failed_quiet
echo [ПОМИЛКА] %CPP_MSG%
pause
popd
exit /b 1

:start_failed_quiet
>>"server\server.log" echo [ПОМИЛКА ЗАПУСКУ] %CPP_MSG%
popd
exit 1
