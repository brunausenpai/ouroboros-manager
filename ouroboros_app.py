import ctypes
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser

if getattr(sys, "frozen", False):
    BUNDLE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    EXE_DIR = os.path.dirname(sys.executable)
else:
    BUNDLE_DIR = os.path.dirname(os.path.abspath(__file__))
    EXE_DIR = BUNDLE_DIR
    if BUNDLE_DIR not in sys.path:
        sys.path.insert(0, BUNDLE_DIR)

import server


def find_free_port(preferred=8742):
    for p in (preferred, 0):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.bind(("127.0.0.1", p))
            port = s.getsockname()[1]
            s.close()
            return port
        except OSError:
            continue
    return preferred


def set_windows_app_id():
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Ouroboros.Manager.PS2.1")
        except Exception:
            pass


def apply_dark_titlebar_and_icon(window_title: str, ico_path: str):
    if sys.platform != "win32":
        return
    try:
        user32 = ctypes.windll.user32
        dwmapi = ctypes.windll.dwmapi
        hwnd = 0
        for _ in range(40):
            hwnd = user32.FindWindowW(None, window_title)
            if hwnd:
                break
            time.sleep(0.1)
        if not hwnd:
            return
        # Enable Windows 10/11 dark titlebar (DWMWA_USE_IMMERSIVE_DARK_MODE = 20)
        val = ctypes.c_int(1)
        dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(val), ctypes.sizeof(val))
        # Set crisp window + taskbar icon from .ico
        if os.path.isfile(ico_path):
            IMAGE_ICON = 1
            LR_LOADFROMFILE = 0x0010
            WM_SETICON = 0x0080
            hicon_big = user32.LoadImageW(0, ico_path, IMAGE_ICON, 48, 48, LR_LOADFROMFILE)
            hicon_small = user32.LoadImageW(0, ico_path, IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
            if hicon_big:
                user32.SendMessageW(hwnd, WM_SETICON, 1, hicon_big)
            if hicon_small:
                user32.SendMessageW(hwnd, WM_SETICON, 0, hicon_small)
    except Exception:
        pass


def find_browser_exe():
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return None


def main():
    set_windows_app_id()
    port = find_free_port(8742)
    srv = server.start_server(port)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    url = f"http://127.0.0.1:{port}"
    title = "Ouroboros Manager — PS2 & PS1"
    ico_path = os.path.join(BUNDLE_DIR, "assets", "ouroboros.ico")

    # Prefer native Win32 WebView2 window via pywebview
    try:
        import webview

        win_ref = {"win": None}

        def native_folder_picker(initial_dir=""):
            w = win_ref["win"]
            if not w:
                return None
            try:
                res = w.create_file_dialog(
                    webview.FOLDER_DIALOG,
                    directory=initial_dir if (initial_dir and os.path.isdir(initial_dir)) else "",
                )
                if res and len(res) > 0:
                    return res[0]
                return ""
            except Exception:
                return None

        server.FOLDER_PICKER_HOOK = native_folder_picker

        win = webview.create_window(
            title,
            url,
            width=1280,
            height=820,
            min_size=(980, 640),
            background_color="#0b0d12",
            text_select=True,
        )
        win_ref["win"] = win

        threading.Thread(
            target=apply_dark_titlebar_and_icon,
            args=(title, ico_path),
            daemon=True,
        ).start()

        webview.start(gui="edgechromium")
        srv.shutdown()
        return
    except Exception:
        pass

    # Fallback: Edge/Chrome standalone --app window
    exe = find_browser_exe()
    profile_dir = os.path.join(EXE_DIR, "data", "app_window_profile")
    os.makedirs(profile_dir, exist_ok=True)
    if exe:
        proc = subprocess.Popen([
            exe,
            f"--app={url}",
            f"--user-data-dir={profile_dir}",
            "--window-size=1280,820",
        ])
        proc.wait()
        srv.shutdown()
    else:
        webbrowser.open(url)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            srv.shutdown()


if __name__ == "__main__":
    main()
