# Як «Чистий Вініл Pro» запускає свій локальний сервер кнопкою з Photoshop

Це написано для агента, який веде інший плагін того самого власника. Власник попросив описати, як
запуск зроблено тут, бо там сервер стартує лише з `.bat`-файла.

Усе нижче — про Windows і про плагін UXP з маніфестом версії 5. Робочі файли лежать у цьому ж
репозиторії (він публічний), у версії 4.21.0:

- [`CleanVinylPro2/uxp-plugin/manifest.json`](https://github.com/malysh-sl2/CleanVinylPro-Beta/blob/cvp2-v4.21.0/CleanVinylPro2/uxp-plugin/manifest.json) — дозволи;
- [`CleanVinylPro2/uxp-plugin/main.js`](https://github.com/malysh-sl2/CleanVinylPro-Beta/blob/cvp2-v4.21.0/CleanVinylPro2/uxp-plugin/main.js) — функції `launchServerViaProtocol` і `probeHealthSilent`;
- [`CleanVinylPro2/server/setup_launcher.py`](https://github.com/malysh-sl2/CleanVinylPro-Beta/blob/cvp2-v4.21.0/CleanVinylPro2/server/setup_launcher.py) — запис у реєстр і скрипт запуску;
- [`CleanVinylPro2/start_gpu_server.bat`](https://github.com/malysh-sl2/CleanVinylPro-Beta/blob/cvp2-v4.21.0/CleanVinylPro2/start_gpu_server.bat) — сам запуск сервера.

## Суть

Плагін UXP не може запустити програму сам: у UXP немає нічого на зразок `child_process`. Adobe
лишає два виходи назовні — `shell.openExternal(адреса)` і `shell.openPath(файл)`. Тут ужито перший:

1. у Windows реєструється власна схема адрес — `cleanvinyl2://`. За неї «відповідає» маленький
   скрипт, який запускає сервер;
2. плагін відкриває адресу `cleanvinyl2://start` і чекає, доки сервер відповість на `GET /health`.

Ланцюжок від кнопки до сервера:

```
кнопка ▶ у панелі
  → shell.openExternal("cleanvinyl2://start")              (плагін)
  → Windows шукає схему в реєстрі                           (HKCU\Software\Classes\cleanvinyl2)
  → wscript.exe "…\server\launch_server_quiet.vbs"          (команда з реєстру)
  → cmd.exe /c "…\start_gpu_server.bat" --quiet             (без вікна)
  → python server.py --quiet                                (слухає 127.0.0.1:18746)
```

## 1. `manifest.json`

```json
"manifestVersion": 5,
"requiredPermissions": {
  "network": { "domains": ["http://127.0.0.1:18746", "http://localhost:18746"] },
  "launchProcess": { "schemes": ["cleanvinyl2"] }
}
```

- `launchProcess.schemes` — без своєї схеми в цьому списку `openExternal` її не відкриє. Документація
  Adobe (Manifest v5): «the `launchProcess` permission must be declared to use `openExternal` or
  `openPath`».
- `network.domains` — щоб `fetch` плагіна дістався локального сервера: адреса з `http://` і з портом.
- Маніфест читається, коли плагін завантажується: після зміни дозволів плагін треба встановити
  заново.

## 2. Плагін

```js
const { shell } = require("uxp");

async function serverAnswers() {
  try {
    const r = await fetch("http://127.0.0.1:18746/health");
    if (!r.ok) return false;
    const info = await r.json();
    return info.app === "cleanvinylpro2";      // на порту саме наш сервер, а не щось інше
  } catch (_) {
    return false;
  }
}

async function startServer() {
  if (await serverAnswers()) return true;      // уже працює — нічого не запускаємо
  let problem = "";
  try {
    problem = await shell.openExternal("cleanvinyl2://start");
  } catch (e) {
    problem = String(e);
  }
  if (problem) return false;                   // заборонено маніфестом, користувач відмовив, …
  const until = Date.now() + 150000;           // холодний старт триває до хвилини й довше
  while (Date.now() < until) {
    await new Promise((resolve) => setTimeout(resolve, 750));
    if (await serverAnswers()) return true;
  }
  return false;
}
```

- За документацією Adobe `openExternal` повертає `Promise<string>`: порожній рядок, якщо вдалося,
  або текст помилки. У нашому `main.js` результат не перевіряється — ловиться лише виняток; перевірку
  рядка, як у прикладі вище, ми в Photoshop не пробували. (З версії 4.22.0 панель запам’ятовує цей
  рядок і повторює його на картці помилки, якщо сервер так і не запустився. Рішень за ним вона не
  приймає: що саме повертає Photoshop після вдалого виклику, у власника ніхто не бачив.)
- Документація обіцяє, що Photoshop спитає згоди користувача («upon either function call, the user
  will get a runtime consent dialog»). Другий параметр `openExternal(url, developerText)` — текст,
  який покажуть у цьому вікні. Власник про таке вікно жодного разу не згадував.
- Чекати треба терпляче і показувати, що йде запуск: Python, бібліотеки й моделі вантажаться
  довго, особливо вперше після ввімкнення комп’ютера. Коротке очікування з написом «помилка» —
  найчастіша причина скарг «не запускається».

## 3. Реєстрація схеми у Windows

Один раз, під час встановлення. Це робить Python-скрипт, який запускає `.bat` інсталятора. Права
адміністратора для цього не потрібні: запис іде в гілку поточного користувача.

```python
import winreg

cmd = f'wscript.exe "{vbs_path}"'      # без %1: текст адреси у команду не потрапляє
with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\cleanvinyl2") as k:
    winreg.SetValueEx(k, "", 0, winreg.REG_SZ, "URL:Clean Vinyl Pro GPU Server")
    winreg.SetValueEx(k, "URL Protocol", 0, winreg.REG_SZ, "")
with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\cleanvinyl2\shell\open\command") as k:
    winreg.SetValueEx(k, "", 0, winreg.REG_SZ, cmd)
```

- Порожнє значення `URL Protocol` — саме воно каже Windows, що цей ключ є схемою адрес.
- `HKEY_CURRENT_USER`: якщо інсталятор запустити «від імені адміністратора» під ІНШИМ обліковим
  записом, схема зареєструється для нього, і в користувача кнопка не працюватиме.
- У команді немає `%1` навмисно: що б не стояло в адресі після `cleanvinyl2://`, у командний рядок
  воно не потрапляє.

## 4. Скрипт, що запускає сервер без вікна

Файл `launch_server_quiet.vbs` пише той самий Python-скрипт — у кодуванні UTF-16, щоб шлях із
пробілами чи кирилицею дійшов цілим (у власника програма лежить у `D:\Plugin Photoshop\…`):

```vb
Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "D:\Plugin Photoshop\CleanVinylPro2"
WshShell.Run "cmd.exe /c """"D:\Plugin Photoshop\CleanVinylPro2\start_gpu_server.bat"" --quiet""", 0, False
```

- Другий параметр `Run` — вигляд вікна: `0` — без вікна, `7` — згорнуте на панелі завдань. Третій,
  `False`, — не чекати, доки програма завершиться.
- Лапки: після розбору VBScript виходить `cmd.exe /c ""шлях з пробілами" --quiet"`; зовнішню пару
  лапок `cmd` знімає сам. Це звичайний спосіб передати `cmd /c` шлях із пробілами разом із
  параметром.
- Чому в реєстрі не сам `.bat`: `.bat` завжди відкриває чорне вікно, а через `wscript` його можна
  сховати.

## 5. `start_gpu_server.bat`

1. Питає `GET /health`. Якщо відповідає наш сервер тієї самої версії — виходить, нічого не
   запускаючи.
2. Якщо Python із цієї папки вже виконує `server.py` (сервер прогрівається) — чекає відповіді до
   10 секунд.
3. Інакше зупиняє той `python`, який слухає порт (стара версія або завислий сервер).
4. Запускає `python server.py --quiet`. З цим параметром сервер пише все, що писав би у вікно, у
   файл `server\server.log`: коли вікна немає, це єдине місце, де видно причину невдалого старту.

Сервер слухає лише `127.0.0.1`. `/health` повертає ім’я програми й версію: і плагін, і `.bat`
перевіряють, що на порту саме цей сервер і саме цієї версії.

## Що перевірено у власника, а що ні

- **Працює в його Photoshop** (Windows, Photoshop 28; версії програми до 4.20.0 включно): дозвіл у
  маніфесті, `openExternal`, ключ у реєстрі `HKCU`, `wscript.exe` зі скриптом VBS, очікування
  `/health`. До 4.20.0 скрипт VBS запускав не `.bat` напряму, а завдання Планувальника Windows
  (`schtasks /Run /TN …`), створене інсталятором «з найвищими правами»: воно стартувало `.bat` у
  згорнутому вікні з правами адміністратора і без запиту UAC. Той варіант — у
  [`setup_launcher.py` версії 4.20.0](https://github.com/malysh-sl2/CleanVinylPro-Beta/blob/cvp2-v4.20.0/CleanVinylPro2/server/setup_launcher.py).
- **Нове у 4.21.0, власник ще не підтвердив:** запуск зовсім без вікна (вигляд `0`), без
  Планувальника і без прав адміністратора. Ні `.bat`, ні VBS тут не запускалися — у середовищі
  розробки немає Windows; їх лише прочитано.
- **Цей опис уже допоміг іншому плагіну.** 4 грудня 2026 року власник написав про свій другий
  плагін, якому дав цей текст: «помогло плагін запускається дякую за пораду». Що саме з описаного
  там ужито (з вікном чи без, через Планувальник чи напряму), тут невідомо.

## Граблі

- **Права адміністратора.** Якщо `.bat` сам просить підвищення прав, при запуску з Photoshop щоразу
  вискакуватиме запит UAC. Краще, щоб сервер прав не потребував: для відеокарти, порту на
  `127.0.0.1` і читання моделей вони не потрібні.
- **Хто може звертатися до сервера.** Браузер дозволяє сторінці будь-якого сайту надсилати запити на
  `http://127.0.0.1`. Сервер, що відповідає всім (`Access-Control-Allow-Origin: *`), віддає такій
  сторінці все, що вміє. У 4.21.0 запитам вебсторінок сервер відмовляє — клас `LocalCallersOnly` у
  [`server.py`](https://github.com/malysh-sl2/CleanVinylPro-Beta/blob/cvp2-v4.21.0/CleanVinylPro2/server/server.py).
  Чи потрібні `fetch` у UXP заголовки CORS у відповіді, у документації Adobe не написано; ми їх поки
  лишили.
- **Сервер без вікна нема як закрити.** Потрібна кнопка в панелі: у нас `POST /shutdown` (сервер
  відповідає і за 0,3 с завершує процес) і кнопки «Зупинити сервер» та «Перезапустити».
- **VBScript зникає з Windows.** Microsoft оголосила, що приблизно з 2027 року він буде вимкнений за
  замовчуванням, а згодом його приберуть зовсім
  ([VBScript deprecation: Timelines and next steps](https://techcommunity.microsoft.com/blog/windows-itpro-blog/vbscript-deprecation-timelines-and-next-steps/4148301)).
  Поки що запуск через `wscript.exe` у власника працює. Заміна, якої ми ще не будували й не
  пробували: у реєстр записати `"<середовище>\Scripts\pythonw.exe" "<папка>\launch.pyw"`, а в
  `launch.pyw` запустити сервер через `subprocess.Popen(..., creationflags=subprocess.CREATE_NO_WINDOW)`.
  `pythonw.exe` не має вікна, і VBScript тоді не потрібен.
