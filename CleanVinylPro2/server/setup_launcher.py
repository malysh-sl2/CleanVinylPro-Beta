import os
import subprocess
import sys


def _save_install_path(root_dir: str):
    try:
        if sys.platform == "win32":
            appdata = os.environ.get("APPDATA") or os.path.expanduser("~")
            data_dir = os.path.join(appdata, "CleanVinylPro2")
        else:
            data_dir = os.path.join(os.path.expanduser("~"), ".cleanvinylpro2")
        os.makedirs(data_dir, exist_ok=True)
        with open(os.path.join(data_dir, "install_path.txt"), "w", encoding="utf-8") as f:
            f.write(root_dir)
    except Exception:
        pass


def _remove_elevated_task() -> str:
    """
    Until 4.20.0 the button of the Photoshop panel started the server through a scheduled task
    ('CleanVinylPro2Server', "run with highest privileges"), so the server worked with Administrator rights. It
    needs none - not for the video card, not for its port, not for the models - and a program that reads pictures
    and answers requests should not have them. The task is removed here; the button starts the server directly.
    Returns "absent", "removed" or "kept" (it exists and could not be removed: this run has no Administrator rights).
    """
    if sys.platform != "win32":
        return "absent"
    try:
        found = subprocess.run(["schtasks", "/Query", "/TN", "CleanVinylPro2Server"], capture_output=True, text=True)
        if found.returncode != 0:
            return "absent"
        gone = subprocess.run(["schtasks", "/Delete", "/TN", "CleanVinylPro2Server", "/F"], capture_output=True, text=True)
        return "removed" if gone.returncode == 0 else "kept"
    except Exception:
        return "kept"


def quiet_vbs(root_dir: str, start_bat: str) -> str:
    """
    The little script Windows runs for cleanvinyl2:// - the address the button of the panel opens. It starts
    start_gpu_server.bat --quiet with NO window (window style 0): no black window on the screen or on the taskbar.
    What the server would print goes to server/server.log; it is stopped from the panel («Зупинити сервер»).
    """
    def esc_vbs(s: str) -> str:
        return s.replace('"', '""')

    return (
        'Set WshShell = CreateObject("WScript.Shell")\r\n'
        f'WshShell.CurrentDirectory = "{esc_vbs(root_dir)}"\r\n'
        f'WshShell.Run "cmd.exe /c """"{esc_vbs(start_bat)}"" --quiet""", 0, False\r\n'
    )


def main():
    server_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.dirname(server_dir)
    start_bat = os.path.join(root_dir, "start_gpu_server.bat")
    vbs_path = os.path.join(server_dir, "launch_server_quiet.vbs")

    _save_install_path(root_dir)
    task = _remove_elevated_task()

    with open(vbs_path, "w", encoding="utf-16", newline="") as f:
        f.write(quiet_vbs(root_dir, start_bat))

    # the scripts of earlier versions (a minimized window; before that, a hidden one of the first program)
    for old_name in ("launch_server_minimized.vbs", "launch_server_hidden.vbs"):
        old_vbs = os.path.join(server_dir, old_name)
        if os.path.exists(old_vbs):
            try:
                os.remove(old_vbs)
            except Exception:
                pass

    if sys.platform == "win32":
        import winreg

        appdata = os.environ.get("APPDATA", "")
        if appdata:
            startup_vbs = os.path.join(
                appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup", "CleanVinylPro2Server.vbs"
            )
            if os.path.exists(startup_vbs):
                try:
                    os.remove(startup_vbs)
                    print("[OK] Видалено старий автозапуск із Windows Startup")
                except Exception:
                    pass

        cmd = f'wscript.exe "{vbs_path}"'
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\cleanvinyl2") as k:
            winreg.SetValueEx(k, "", 0, winreg.REG_SZ, "URL:Clean Vinyl Pro GPU Server")
            winreg.SetValueEx(k, "URL Protocol", 0, winreg.REG_SZ, "")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\cleanvinyl2\shell\open\command") as k:
            winreg.SetValueEx(k, "", 0, winreg.REG_SZ, cmd)
        print("[OK] Зареєстровано запуск GPU-сервера прямо з Photoshop (cleanvinyl2://) - без вікна")
        if task == "removed":
            print("[OK] Видалено старе завдання CleanVinylPro2Server: сервер більше не працює з правами Адміністратора")
        elif task == "kept":
            print("[INFO] Старе завдання CleanVinylPro2Server лишилося (його видаляє лише запуск від імені "
                  "Адміністратора). Воно більше не використовується і нічому не заважає.")
    else:
        print("Non-Windows platform detected; created the quiet-start VBS:", vbs_path)


if __name__ == "__main__":
    main()
