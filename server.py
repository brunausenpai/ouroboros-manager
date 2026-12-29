import json
import mimetypes
import os
import sys
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from core.databases import (
    autocomplete_games,
    get_db_stats,
    init_db,
    search_all_manuals_for_game,
    search_launchbox_game,
    update_databases,
)
from core.downloader import (
    download_art_image,
    download_manual_pdf,
    http_get_bytes,
    normalize_art_dir_to_png,
    read_opl_cfg,
    remove_existing_slot_files,
    save_art_image_bytes,
    save_manual_pdf_bytes,
    write_opl_cfg,
)
from core.iso_scanner import organize_opl_folder, scan_ps2_folder
from core.usb_drives import create_opl_folders, format_usb_for_ps2, list_windows_drives

if getattr(sys, "frozen", False):
    BUNDLE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    APP_DIR = os.path.dirname(sys.executable)
else:
    BUNDLE_DIR = os.path.dirname(os.path.abspath(__file__))
    APP_DIR = BUNDLE_DIR

DATA_DIR = os.path.join(APP_DIR, "data")
WEB_DIR = os.path.join(BUNDLE_DIR, "web")
DB_PATH = os.path.join(DATA_DIR, "ouroboros_db.sqlite")
ZIP_PATH = os.path.join(DATA_DIR, "Metadata.zip")
SETTINGS_PATH = os.path.join(DATA_DIR, "settings.json")


class AppState:
    def __init__(self):
        os.makedirs(DATA_DIR, exist_ok=True)
        init_db(DB_PATH)
        self.lock = threading.Lock()
        self.settings = self._load_settings()
        self.games = []
        self.task = {"running": False, "kind": "", "pct": 0, "message": "", "logs": [], "cancel": False}
        if self.settings.get("root_dir") and os.path.isdir(self.settings["root_dir"]):
            self.games = scan_ps2_folder(self.settings["root_dir"])

    def _load_settings(self):
        defaults = {
            "root_dir": r"E:\\" if os.path.isdir(r"E:\\") else "",
            "profile": "ps2",
            "convert_pdf_ps2": True,
            "write_cfg": True,
            "lang": "pt",
        }
        if os.path.isfile(SETTINGS_PATH):
            try:
                with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
                    defaults.update(json.load(f))
            except Exception:
                pass
        return defaults

    def save_settings(self):
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(self.settings, f, indent=2, ensure_ascii=False)

    def rescan(self):
        rd = self.settings.get("root_dir", "")
        if rd and os.path.isdir(rd):
            normalize_art_dir_to_png(os.path.join(rd, "ART"))
            self.games = scan_ps2_folder(rd)
        else:
            self.games = []
        return self.games

    def set_task(self, running, kind="", pct=0, message="", log_line=None):
        with self.lock:
            self.task["running"] = running
            if kind:
                self.task["kind"] = kind
            self.task["pct"] = pct
            if message is not None:
                self.task["message"] = message
            if log_line:
                self.task["logs"].append(log_line)
                if len(self.task["logs"]) > 120:
                    self.task["logs"] = self.task["logs"][-120:]

    def find_game(self, game_id):
        for g in self.games:
            if g["game_id"].upper() == game_id.upper():
                return g
        return None


STATE = AppState()


FOLDER_PICKER_HOOK = None


def pick_windows_folder(initial_dir=""):
    if FOLDER_PICKER_HOOK is not None:
        try:
            chosen = FOLDER_PICKER_HOOK(initial_dir)
            if chosen is not None:
                return chosen
        except Exception:
            pass
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        chosen = filedialog.askdirectory(title="Selecione a raiz do Pendrive / HD PS2 (ex: E:\\)", initialdir=initial_dir or None)
        root.destroy()
        return chosen or ""
    except Exception:
        return ""


def run_db_update_thread():
    STATE.task["logs"] = []
    STATE.task["cancel"] = False
    STATE.set_task(True, "db_update", 1, "Iniciando atualização do LaunchBox + VideoGameManual...")
    try:
        def cb(pct, msg):
            STATE.set_task(True, "db_update", pct, msg, msg)
        update_databases(DB_PATH, ZIP_PATH, progress_cb=cb)
        STATE.set_task(False, "db_update", 100, "Banco de dados atualizado com sucesso!")
    except Exception as e:
        STATE.set_task(False, "db_update", 0, f"Erro ao atualizar banco: {e}", f"[ERRO] {e}")


def download_single_game_all(game, slots, custom_query="", force=False):
    root_dir = STATE.settings["root_dir"]
    art_dir = os.path.join(root_dir, "ART")
    profile = STATE.settings.get("profile", "ps2")
    conv_pdf = STATE.settings.get("convert_pdf_ps2", True)
    platform = game.get("platform", "ps2")
    q = custom_query.strip() or game["title"]

    lb = search_launchbox_game(DB_PATH, q, platform=platform)

    downloaded = []
    errors = []

    if lb:
        cands = lb.get("candidates", {})
        for slot in ("BG", "LGO", "COV", "COV2", "LAB", "ICO", "SCR", "SCR2"):
            if slot not in slots:
                continue
            if not force and slot in game["art"]:
                continue
            if cands.get(slot):
                try:
                    download_art_image(cands[slot][0]["url"], art_dir, game["game_id"], slot, profile=profile, platform=platform)
                    downloaded.append(slot)
                except Exception as e:
                    errors.append(f"{slot}: {e}")

        if STATE.settings.get("write_cfg", True):
            try:
                write_opl_cfg(root_dir, game["game_id"], {
                    "Title": lb.get("name") or game["title"],
                    "Genre": lb.get("genres", ""),
                    "Developer": lb.get("developer", ""),
                    "Release": lb.get("release_year", ""),
                    "Description": (lb.get("overview") or "")[:240],
                    "Media": "PS1" if platform == "ps1" else game["media"],
                    "Format": game["format"],
                })
            except Exception:
                pass

    if "MANUAL" in slots and (force or "MANUAL" not in game["art"]):
        mans = search_all_manuals_for_game(DB_PATH, q, lb=lb, stop_on_first_good=True, platform=platform)
        manual_pick = mans[0] if (mans and mans[0].get("score", 0) >= 0.72) else None
        if manual_pick:
            try:
                res = download_manual_pdf(manual_pick["url"], art_dir, game["game_id"], convert_for_ps2=conv_pdf)
                src = manual_pick.get("source", "VGM")
                downloaded.append(f"PDF {src} ({res['size']//1024} KB)")
            except Exception as e:
                errors.append(f"PDF: {e}")

    return {"downloaded": downloaded, "errors": errors, "matched": lb.get("name", "")}


def run_batch_download_thread(slots, force, platform_filter="all"):
    STATE.task["logs"] = []
    STATE.task["cancel"] = False
    games = STATE.rescan()
    if platform_filter in ("ps1", "ps2"):
        games = [g for g in games if g.get("platform", "ps2") == platform_filter]
    total = len(games)
    if total == 0:
        STATE.set_task(False, "batch", 100, "Nenhum jogo encontrado na pasta.")
        return

    STATE.set_task(True, "batch", 1, f"Iniciando download em lote para {total} jogos...", f"=== Lote: {total} jogos ===")
    for idx, g in enumerate(games):
        if STATE.task.get("cancel"):
            STATE.set_task(False, "batch", int((idx / total) * 100), "Download em lote cancelado.", "[CANCELADO]")
            return
        pct = int((idx / total) * 100)
        ptag = g.get("platform", "ps2").upper()
        STATE.set_task(True, "batch", pct, f"[{idx+1}/{total}] [{ptag}] {g['title']} ({g['game_id']})...")
        res = download_single_game_all(g, slots, force=force)
        got = ", ".join(res["downloaded"]) if res["downloaded"] else "sem novidades"
        line = f"[{idx+1}/{total}] [{ptag}] {g['game_id']} · {g['title']}: {got}"
        if res["errors"]:
            line += " | erros: " + "; ".join(res["errors"][:2])
        STATE.set_task(True, "batch", int(((idx + 1) / total) * 100), line, line)

    STATE.rescan()
    STATE.set_task(False, "batch", 100, f"Download em lote concluído para {total} jogos!", "=== Concluído! ===")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_json(self, obj, code=200):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0:
            return {}
        return json.loads(self.rfile.read(n).decode("utf-8"))

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/" or path == "/index.html":
            fp = os.path.join(WEB_DIR, "index.html")
            with open(fp, "rb") as f:
                raw = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return

        if path in ("/assets/ouroboros.png", "/favicon.ico"):
            fname = "ouroboros.ico" if path == "/favicon.ico" else "ouroboros.png"
            fp = os.path.join(BUNDLE_DIR, "assets", fname)
            if not os.path.isfile(fp):
                self.send_error(404)
                return
            with open(fp, "rb") as f:
                raw = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "image/x-icon" if fname.endswith(".ico") else "image/png")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "public, max-age=86400")
            self.end_headers()
            self.wfile.write(raw)
            return

        if path == "/api/status":
            self._send_json({
                "settings": STATE.settings,
                "db": get_db_stats(DB_PATH),
                "task": STATE.task,
                "game_count": len(STATE.games),
            })
            return

        if path == "/api/task":
            self._send_json(STATE.task)
            return

        if path == "/api/games":
            rescan = qs.get("rescan", ["0"])[0] == "1"
            games = STATE.rescan() if rescan else STATE.games
            self._send_json({"root_dir": STATE.settings.get("root_dir", ""), "games": games})
            return

        if path == "/api/drives":
            self._send_json({
                "drives": list_windows_drives(),
                "current_root": STATE.settings.get("root_dir", ""),
            })
            return

        if path == "/api/search-games":
            q = qs.get("q", [""])[0].strip()
            plat = qs.get("platform", ["ps2"])[0].strip().lower()
            self._send_json({"query": q, "platform": plat, "results": autocomplete_games(DB_PATH, q, platform=plat, limit=12)})
            return

        if path.startswith("/api/game/") and path.endswith("/candidates"):
            gid = urllib.parse.unquote(path[len("/api/game/") : -len("/candidates")])
            g = STATE.find_game(gid)
            q = qs.get("q", [""])[0].strip() or (g["title"] if g else gid)
            slot = qs.get("slot", [""])[0].upper()
            plat = qs.get("platform", [""])[0].strip().lower() or (g.get("platform", "ps2") if g else "ps2")
            lb = search_launchbox_game(DB_PATH, q, platform=plat)
            manuals = []
            if slot in ("", "MANUAL"):
                manuals = search_all_manuals_for_game(DB_PATH, q, lb=lb, stop_on_first_good=False, platform=plat)
            self._send_json({"query": q, "platform": plat, "launchbox": lb if slot != "MANUAL" else {}, "manuals": manuals})
            return

        if path.startswith("/api/game/") and path.endswith("/cfg"):
            gid = urllib.parse.unquote(path[len("/api/game/") : -len("/cfg")])
            cfg = read_opl_cfg(STATE.settings.get("root_dir", ""), gid)
            self._send_json({"game_id": gid, "cfg": cfg})
            return

        if path.startswith("/api/local-art/"):
            fname = os.path.basename(urllib.parse.unquote(path[len("/api/local-art/") :]))
            fpath = os.path.join(STATE.settings.get("root_dir", ""), "ART", fname)
            if not os.path.isfile(fpath):
                self.send_error(404)
                return
            ctype, _ = mimetypes.guess_type(fpath)
            with open(fpath, "rb") as f:
                raw = f.read()
            self.send_response(200)
            self.send_header("Content-Type", ctype or "application/octet-stream")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)
            return

        if path == "/api/proxy-thumb":
            url = qs.get("url", [""])[0]
            if not url.startswith("https://images.launchbox-app.com/"):
                self.send_error(400)
                return
            try:
                raw = http_get_bytes(url, timeout=20)
                ctype = "image/png" if url.lower().endswith(".png") else "image/jpeg"
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Cache-Control", "public, max-age=3600")
                self.end_headers()
                self.wfile.write(raw)
            except Exception:
                self.send_error(502)
            return

        self.send_error(404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        # Binary local file upload for manual art/PDF import
        if path.startswith("/api/game/") and path.endswith("/upload-art"):
            gid = urllib.parse.unquote(path[len("/api/game/") : -len("/upload-art")])
            slot = qs.get("slot", [""])[0].upper()
            g = STATE.find_game(gid)
            plat = qs.get("platform", [""])[0].strip().lower() or (g.get("platform", "ps2") if g else "ps2")
            art_dir = os.path.join(STATE.settings.get("root_dir", ""), "ART")
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0:
                self._send_json({"ok": False, "error": "Arquivo vazio."}, 400)
                return
            raw = self.rfile.read(n)
            try:
                if slot == "MANUAL":
                    res = save_manual_pdf_bytes(raw, art_dir, gid, convert_for_ps2=STATE.settings.get("convert_pdf_ps2", True))
                else:
                    out = save_art_image_bytes(raw, art_dir, gid, slot, profile=STATE.settings.get("profile", "ps2"), platform=plat)
                    res = {"path": out}
                STATE.rescan()
                self._send_json({"ok": True, "result": res, "game": STATE.find_game(gid)})
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, 400)
            return

        body = self._read_json()

        if path == "/api/pick-folder":
            chosen = pick_windows_folder(STATE.settings.get("root_dir", ""))
            if chosen:
                STATE.settings["root_dir"] = os.path.normpath(chosen)
                STATE.save_settings()
                games = STATE.rescan()
                self._send_json({"ok": True, "root_dir": STATE.settings["root_dir"], "games": games})
            else:
                self._send_json({"ok": False, "root_dir": STATE.settings.get("root_dir", "")})
            return

        if path == "/api/set-folder":
            rd = body.get("root_dir", "").strip()
            if rd and os.path.isdir(rd):
                STATE.settings["root_dir"] = os.path.normpath(rd)
                STATE.save_settings()
                games = STATE.rescan()
                self._send_json({"ok": True, "root_dir": STATE.settings["root_dir"], "games": games})
            else:
                self._send_json({"ok": False, "error": "Pasta não encontrada."}, 400)
            return

        if path == "/api/drives/prepare":
            rd = body.get("path", "").strip()
            if not rd or not os.path.isdir(rd):
                self._send_json({"ok": False, "error": "Disco ou pasta não encontrado."}, 400)
                return
            try:
                created = create_opl_folders(rd)
                STATE.settings["root_dir"] = os.path.normpath(rd)
                STATE.save_settings()
                games = STATE.rescan()
                self._send_json({
                    "ok": True,
                    "root_dir": STATE.settings["root_dir"],
                    "created_folders": created,
                    "games": games,
                })
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, 500)
            return

        if path == "/api/drives/format":
            letter = body.get("letter", "")
            fs = body.get("filesystem", "exFAT")
            label = body.get("label", "OUROBOROS")
            try:
                res = format_usb_for_ps2(letter, filesystem=fs, label=label)
                STATE.settings["root_dir"] = os.path.normpath(res["path"])
                STATE.save_settings()
                games = STATE.rescan()
                self._send_json({
                    "ok": True,
                    "result": res,
                    "root_dir": STATE.settings["root_dir"],
                    "games": games,
                })
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, 400)
            return

        if path == "/api/settings":
            for k in ("profile", "convert_pdf_ps2", "write_cfg", "lang"):
                if k in body:
                    STATE.settings[k] = body[k]
            STATE.save_settings()
            self._send_json({"ok": True, "settings": STATE.settings})
            return

        if path == "/api/db/update":
            if not STATE.task["running"]:
                threading.Thread(target=run_db_update_thread, daemon=True).start()
            self._send_json({"ok": True})
            return

        if path == "/api/task/cancel":
            STATE.task["cancel"] = True
            self._send_json({"ok": True})
            return

        if path == "/api/organize":
            rd = STATE.settings.get("root_dir", "")
            if not rd or not os.path.isdir(rd):
                self._send_json({"ok": False, "error": "Selecione uma pasta primeiro."}, 400)
                return
            res = organize_opl_folder(rd, rename_files=bool(body.get("rename_files", False)))
            STATE.rescan()
            self._send_json({"ok": True, "result": res, "games": STATE.games})
            return

        if path == "/api/open-art-dir":
            rd = STATE.settings.get("root_dir", "")
            art_dir = os.path.join(rd, "ART") if rd else ""
            if art_dir:
                os.makedirs(art_dir, exist_ok=True)
                try:
                    os.startfile(art_dir)
                    self._send_json({"ok": True, "path": art_dir})
                except Exception as e:
                    self._send_json({"ok": False, "error": str(e)}, 500)
            else:
                self._send_json({"ok": False, "error": "No folder selected."}, 400)
            return

        if path == "/api/batch/download":
            if not STATE.task["running"]:
                slots = body.get("slots") or ["BG", "LGO", "COV", "COV2", "LAB", "ICO", "SCR", "SCR2", "MANUAL"]
                force = bool(body.get("force", False))
                plat_filter = str(body.get("platform", "all")).strip().lower()
                threading.Thread(target=run_batch_download_thread, args=(slots, force, plat_filter), daemon=True).start()
            self._send_json({"ok": True})
            return

        if path.startswith("/api/game/") and path.endswith("/download"):
            gid = urllib.parse.unquote(path[len("/api/game/") : -len("/download")])
            g = STATE.find_game(gid)
            if not g:
                self._send_json({"ok": False, "error": "Jogo não encontrado."}, 404)
                return
            slots = body.get("slots") or ["BG", "LGO", "COV", "COV2", "LAB", "ICO", "SCR", "SCR2", "MANUAL"]
            res = download_single_game_all(g, slots, custom_query=body.get("query", ""), force=bool(body.get("force", True)))
            STATE.rescan()
            self._send_json({"ok": True, "result": res, "game": STATE.find_game(gid)})
            return

        if path.startswith("/api/game/") and path.endswith("/set-art"):
            gid = urllib.parse.unquote(path[len("/api/game/") : -len("/set-art")])
            slot = body.get("slot", "").upper()
            url = body.get("url", "")
            g = STATE.find_game(gid)
            plat = str(body.get("platform") or (g.get("platform", "ps2") if g else "ps2")).strip().lower()
            art_dir = os.path.join(STATE.settings.get("root_dir", ""), "ART")
            try:
                if slot == "MANUAL":
                    res = download_manual_pdf(url, art_dir, gid, convert_for_ps2=STATE.settings.get("convert_pdf_ps2", True))
                else:
                    out = download_art_image(url, art_dir, gid, slot, profile=STATE.settings.get("profile", "ps2"), platform=plat)
                    res = {"path": out}
                STATE.rescan()
                self._send_json({"ok": True, "result": res, "game": STATE.find_game(gid)})
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, 500)
            return

        if path.startswith("/api/game/") and path.endswith("/delete-art"):
            gid = urllib.parse.unquote(path[len("/api/game/") : -len("/delete-art")])
            slot = body.get("slot", "").upper()
            art_dir = os.path.join(STATE.settings.get("root_dir", ""), "ART")
            remove_existing_slot_files(art_dir, gid, slot)
            STATE.rescan()
            self._send_json({"ok": True, "game": STATE.find_game(gid)})
            return

        if path.startswith("/api/game/") and path.endswith("/cfg"):
            gid = urllib.parse.unquote(path[len("/api/game/") : -len("/cfg")])
            write_opl_cfg(STATE.settings.get("root_dir", ""), gid, body.get("cfg", {}))
            STATE.rescan()
            self._send_json({"ok": True, "game": STATE.find_game(gid)})
            return

        self.send_error(404)


def start_server(port=8742):
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    return srv


if __name__ == "__main__":
    srv = start_server(8742)
    print("Ouroboros Manager rodando em http://127.0.0.1:8742")
    srv.serve_forever()
