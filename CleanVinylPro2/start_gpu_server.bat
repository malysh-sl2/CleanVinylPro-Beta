@echo off
chcp 65001 >nul
setlocal EnableExtensions

:: Як запускається сервер:
::   подвійний клік по цьому файлу - сервер працює у цьому вікні, усе видно;
::   --quiet - без вікна: так його запускає кнопка в панелі Photoshop
::             (файл server\launch_server_quiet.vbs). Усе, що сервер написав би
::             у вікно, записується у файл server\server.log, а зупиняється він
::             кнопкою в панелі.
::   --no-elevate, --direct - так сервер запускали версії до 4.20.0; тепер це те саме,
::             що подвійний клік.
:: Права Адміністратора серверу не потрібні - з версії 4.21.0 він їх не просить.
set "CVP_QUIET=0"
if /i "%~1"=="--quiet" set "CVP_QUIET=1"

pushd "%~dp0"

set "CVP_MSG=Середовище ще не встановлено. Спочатку запустіть install_windows.bat."
if not exist "server\.venv\Scripts\python.exe" goto :start_failed

:: Python могли перенести або перевстановити: тоді середовище є, але не запускається
set "CVP_MSG=Середовище Python не запускається - схоже, Python перенесли або видалили. Запустіть install_windows.bat: він полагодить це без повторного завантаження."
"server\.venv\Scripts\python.exe" -c "import sys" >nul 2>nul
if errorlevel 1 goto :start_failed

:: 1. Справжня HTTP-перевірка чи вже працює саме сервер Clean Vinyl Pro v4.21.0 на порту 18746
"server\.venv\Scripts\python.exe" -c "import json, sys, urllib.request; r=urllib.request.urlopen('http://127.0.0.1:18746/health', timeout=2); d=json.loads(r.read().decode('utf-8')); sys.exit(0 if d.get('ok') and d.get('app')=='cleanvinylpro2' and d.get('version')=='4.21.0' else 1)" >nul 2>&1
if not errorlevel 1 (
    echo [OK] AI GPU сервер Clean Vinyl Pro v4.21.0 вже запущено на http://127.0.0.1:18746
    timeout /t 1 /nobreak >nul
    popd
    if /i "%~1"=="--no-elevate" exit 0
    if /i "%~1"=="--direct" exit 0
    if "%CVP_QUIET%"=="1" exit 0
    exit /b 0
)

:: 2. Перевірка, чи процес python.exe САМЕ З ЦІЄЇ ПАПКИ вже зараз прогрівається після першого запуску
::    (стара програма Clean Vinyl Pro може працювати поруч - її процес сюди не рахується)
powershell -NoProfile -Command "$root = (Get-Location).Path.TrimEnd('\') + '\server\.venv\'; $p = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.Name -like 'python*' -and $_.ExecutablePath -and $_.ExecutablePath.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase) -and $_.CommandLine -like '*server.py*' }; if ($p) { exit 0 } else { exit 1 }" >nul 2>&1
if not errorlevel 1 (
    echo Сервер Clean Vinyl Pro вже запускається, чекаємо готовності порту 18746...
    for /l %%i in (1,1,10) do (
        timeout /t 1 /nobreak >nul
        "server\.venv\Scripts\python.exe" -c "import json, sys, urllib.request; r=urllib.request.urlopen('http://127.0.0.1:18746/health', timeout=2); d=json.loads(r.read().decode('utf-8')); sys.exit(0 if d.get('ok') and d.get('app')=='cleanvinylpro2' and d.get('version')=='4.21.0' else 1)" >nul 2>&1
        if not errorlevel 1 (
            echo [OK] AI GPU сервер Clean Vinyl Pro v4.21.0 готовий!
            popd
            if /i "%~1"=="--no-elevate" exit 0
            if /i "%~1"=="--direct" exit 0
            if "%CVP_QUIET%"=="1" exit 0
            exit /b 0
        )
    )
)

:: 3. Зупиняємо ТІЛЬКИ процес python, який сам слухає (LISTENING) порт 18746 (НІКОЛИ не чіпаємо Photoshop.exe!)
set "FOUND_OLD=0"
for /f "tokens=5" %%p in ('netstat -ano 2^>nul ^| findstr /R /C:"127\.0\.0\.1:18746 .*LISTENING" /C:"0\.0\.0\.0:18746 .*LISTENING"') do (
    if not "%%p"=="0" (
        tasklist /FI "PID eq %%p" /NH 2>nul | findstr /I "python" >nul 2>&1
        if not errorlevel 1 (
            set "FOUND_OLD=1"
            taskkill /F /PID %%p >nul 2>nul
        )
    )
)
if "%FOUND_OLD%"=="1" (
    echo Зупинено попередню або завислу версію сервера на порту 18746...
    timeout /t 1 /nobreak >nul
)

:: 4. Порт досі зайнятий? Тоді там сервер, запущений із правами Адміністратора (так його запускали
::    версії до 4.20.0): без таких самих прав його звідси не зупинити
set "CVP_BUSY=0"
for /f "tokens=5" %%p in ('netstat -ano 2^>nul ^| findstr /R /C:"127\.0\.0\.1:18746 .*LISTENING" /C:"0\.0\.0\.0:18746 .*LISTENING"') do (
    if not "%%p"=="0" set "CVP_BUSY=1"
)
set "CVP_MSG=Порт 18746 зайнятий сервером, який запущено з правами Адміністратора. Закрийте його вікно або запустіть restart_gpu_server.bat від імені адміністратора - один раз, далі права не знадобляться."
if "%CVP_BUSY%"=="1" goto :start_failed

if "%CVP_QUIET%"=="1" goto :run_quiet

echo Запуск AI GPU сервера Clean Vinyl Pro v4.21.0...
echo (Ви можете згорнути це вікно, але не закривайте його під час роботи у Photoshop)
echo.
"server\.venv\Scripts\python.exe" "server\server.py"
if errorlevel 1 (
    echo.
    echo [ПОМИЛКА] Сервер завершився з помилкою. Перегляньте повідомлення вище.
)
pause
popd
exit /b 0

:: Запуск без вікна: сервер сам пише свій журнал у server\server.log (параметр --quiet)
:run_quiet
"server\.venv\Scripts\python.exe" "server\server.py" --quiet
popd
exit 0

:: Запуск не вдався. У вікні причину видно одразу; без вікна вона записується в журнал,
:: а панель у Photoshop сама скаже, що сервер не відповів.
:start_failed
if "%CVP_QUIET%"=="1" goto :start_failed_quiet
echo [ПОМИЛКА] %CVP_MSG%
pause
popd
exit /b 1

:start_failed_quiet
>>"server\server.log" echo [ПОМИЛКА ЗАПУСКУ] %CVP_MSG%
popd
exit 1
