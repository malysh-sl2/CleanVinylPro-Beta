@echo off
chcp 65001 >nul
setlocal EnableExtensions

:: Прибирає з Windows усе, чим програма запускає свій сервер: сам сервер, якщо він працює,
:: запуск кнопкою з Photoshop (cleanvinyl2://) і те, що лишилося від старих версій
:: (автозапуск разом із Windows, завдання CleanVinylPro2Server). Після цього папку програми
:: можна видалити. Пресети й налаштування (%APPDATA%\CleanVinylPro2) не чіпаються.

:: 1. Сервер, якщо працює: зайнятий ним файл Windows не дасть видалити
set "CVP_BUSY=0"
for /f "tokens=5" %%p in ('netstat -ano 2^>nul ^| findstr /R /C:"127\.0\.0\.1:18746 .*LISTENING" /C:"0\.0\.0\.0:18746 .*LISTENING"') do (
    if not "%%p"=="0" (
        tasklist /FI "PID eq %%p" /NH 2>nul | findstr /I "python" >nul 2>&1
        if not errorlevel 1 taskkill /F /PID %%p >nul 2>nul
    )
)
timeout /t 1 /nobreak >nul
for /f "tokens=5" %%p in ('netstat -ano 2^>nul ^| findstr /R /C:"127\.0\.0\.1:18746 .*LISTENING" /C:"0\.0\.0\.0:18746 .*LISTENING"') do (
    if not "%%p"=="0" set "CVP_BUSY=1"
)
if "%CVP_BUSY%"=="1" echo [УВАГА] Сервер не зупинився: його запущено з правами Адміністратора.
if "%CVP_BUSY%"=="0" echo [OK] Сервер не працює.

:: 2. Автозапуск разом із Windows - його ставили лише дуже старі версії
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\CleanVinylPro2Server.vbs"
if exist "%STARTUP%" del "%STARTUP%"
echo [OK] Автозапуску разом із Windows немає.

:: 3. Завдання CleanVinylPro2Server - ним сервер запускали версії до 4.20.0
set "CVP_TASK=0"
schtasks /Query /TN "CleanVinylPro2Server" >nul 2>nul
if not errorlevel 1 set "CVP_TASK=1"
if "%CVP_TASK%"=="1" schtasks /Delete /TN "CleanVinylPro2Server" /F >nul 2>nul
schtasks /Query /TN "CleanVinylPro2Server" >nul 2>nul
if not errorlevel 1 set "CVP_TASK=2"
if "%CVP_TASK%"=="0" echo [OK] Завдання CleanVinylPro2Server немає.
if "%CVP_TASK%"=="1" echo [OK] Завдання CleanVinylPro2Server видалено.
if "%CVP_TASK%"=="2" echo [УВАГА] Завдання CleanVinylPro2Server не видалилося: потрібні права Адміністратора.

:: 4. Запуск кнопкою з Photoshop
reg delete "HKCU\Software\Classes\cleanvinyl2" /f >nul 2>nul
echo [OK] Запуск сервера з Photoshop (cleanvinyl2://) вимкнено.

echo.
if "%CVP_BUSY%%CVP_TASK%"=="00" goto :all_done
if "%CVP_BUSY%%CVP_TASK%"=="01" goto :all_done
echo Щоб прибрати й те, що позначено словом УВАГА: клацніть цей файл правою кнопкою
echo і виберіть «Запуск від імені адміністратора».
pause
exit /b 1

:all_done
echo Готово. Щоб знову запускати сервер із Photoshop, запустіть install_windows.bat.
pause
exit /b 0
