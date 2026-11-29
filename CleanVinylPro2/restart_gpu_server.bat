@echo off
chcp 65001 >nul
setlocal EnableExtensions

:: Зупиняє сервер, якщо він працює, і запускає його знову - у цьому вікні.
:: Те саме робить кнопка «Перезапустити» в панелі Photoshop (там сервер працює без вікна).
:: Права Адміністратора не потрібні. Виняток - сервер, запущений версією до 4.20.0:
:: він працює з такими правами, і зупинити його можна лише з ними (про це буде сказано).

pushd "%~dp0"

if not exist "server\.venv\Scripts\python.exe" (
    echo [ПОМИЛКА] Середовище ще не встановлено!
    echo Спочатку запустіть install_windows.bat.
    pause
    popd
    exit /b 1
)

:: Python могли перенести або перевстановити: тоді середовище є, але не запускається
"server\.venv\Scripts\python.exe" -c "import sys" >nul 2>nul
if errorlevel 1 (
    echo [ПОМИЛКА] Середовище Python не запускається - схоже, Python перенесли або видалили.
    echo Запустіть install_windows.bat: він полагодить це без повторного завантаження.
    pause
    popd
    exit /b 1
)

echo Зупиняємо попередній фоновий сервер Clean Vinyl Pro (якщо працював)...
for /f "tokens=5" %%p in ('netstat -ano 2^>nul ^| findstr /R /C:"127\.0\.0\.1:18746 .*LISTENING" /C:"0\.0\.0\.0:18746 .*LISTENING"') do (
    if not "%%p"=="0" (
        tasklist /FI "PID eq %%p" /NH 2>nul | findstr /I "python" >nul 2>&1
        if not errorlevel 1 taskkill /F /PID %%p >nul 2>nul
    )
)
timeout /t 1 /nobreak >nul

:: Порт досі зайнятий - там сервер із правами Адміністратора, звідси його не зупинити
set "CVP_BUSY=0"
for /f "tokens=5" %%p in ('netstat -ano 2^>nul ^| findstr /R /C:"127\.0\.0\.1:18746 .*LISTENING" /C:"0\.0\.0\.0:18746 .*LISTENING"') do (
    if not "%%p"=="0" set "CVP_BUSY=1"
)
if "%CVP_BUSY%"=="1" goto :still_busy

echo Запускаємо оновлений AI GPU сервер Clean Vinyl Pro v4.20.0...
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

:still_busy
echo.
echo [УВАГА] Попередній сервер не зупинився: його запущено з правами Адміністратора
echo         - так сервер запускали версії до 4.20.0.
echo Що зробити - один раз, далі права не знадобляться:
echo   закрийте вікно того сервера, якщо воно є на панелі завдань, або
echo   клацніть цей файл правою кнопкою і виберіть «Запуск від імені адміністратора».
pause
popd
exit /b 1
