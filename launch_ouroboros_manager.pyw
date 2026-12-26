import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser

APP_DIR = os.path.dirname(os.path.abspath(__file__))
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

from server import start_server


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
    port = find_free_port(8742)
    srv = start_server(port)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    url = f"http://127.0.0.1:{port}"
    exe = find_browser_exe()
    profile_dir = os.path.join(APP_DIR, "data", "app_window_profile")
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
