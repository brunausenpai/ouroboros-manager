import json
import os
import re
import sqlite3
import urllib.parse
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from difflib import SequenceMatcher

HDR = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}

LB_URL = "https://gamesdb.launchbox-app.com/Metadata.zip"
VGM_PS2_BASE = "https://www.videogamemanual.com/PS2/"
VGM_PS1_BASE = "https://www.videogamemanual.com/ps1/"

TYPE_TO_SLOT = {
    "Fanart - Background": "BG",
    "Screenshot - Game Title": "BG_TITLE",
    "Screenshot - Gameplay": "BG_GAMEPLAY",
    "Clear Logo": "LGO",
    "Disc": "ICO",
    "Box - Front": "COV",
    "Box - Back": "COV2",
    "Box - Spine": "LAB",
}

KNOWN_CACHED_ZIPS = [
    r"C:\Users\bruno\.gemini\antigravity\brain\119bcfcb-ccaf-4a90-a5c7-c47ab5d790b1\scratch\launchbox_metadata.zip",
]


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (s or "").lower())


def clean_game_query(query: str) -> str:
    q = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", query or "")
    q = re.sub(r"\b(?:disc|disk|cd)\s*[0-9]+\b", " ", q, flags=re.I)
    return re.sub(r"\s+", " ", q).strip()


def norm_platform(platform: str) -> str:
    p = (platform or "ps2").strip().lower()
    if p in ("ps1", "psx", "pops", "playstation", "sony playstation"):
        return "ps1"
    if p == "all":
        return "all"
    return "ps2"


def init_db(db_path: str):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    con = sqlite3.connect(db_path)
    con.executescript("""
        CREATE TABLE IF NOT EXISTS games (
            db_id TEXT PRIMARY KEY,
            platform TEXT NOT NULL DEFAULT 'ps2',
            name TEXT NOT NULL,
            norm_name TEXT NOT NULL,
            release_year TEXT,
            developer TEXT,
            publisher TEXT,
            genres TEXT,
            overview TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_games_norm ON games(norm_name);

        CREATE TABLE IF NOT EXISTS alt_names (
            db_id TEXT NOT NULL,
            alt_name TEXT NOT NULL,
            norm_alt TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_alt_norm ON alt_names(norm_alt);

        CREATE TABLE IF NOT EXISTS images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            db_id TEXT NOT NULL,
            slot TEXT NOT NULL,
            filename TEXT NOT NULL,
            region TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_images_db ON images(db_id, slot);

        CREATE TABLE IF NOT EXISTS manuals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT NOT NULL DEFAULT 'ps2',
            title TEXT NOT NULL,
            norm_title TEXT NOT NULL,
            url TEXT NOT NULL UNIQUE,
            region TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_manuals_norm ON manuals(norm_title);
    """)

    # Auto-migrate older PS2-only databases cleanly
    cur = con.cursor()
    g_cols = {r[1] for r in cur.execute("PRAGMA table_info(games)").fetchall()}
    if "platform" not in g_cols:
        cur.execute("ALTER TABLE games ADD COLUMN platform TEXT NOT NULL DEFAULT 'ps2'")
    m_cols = {r[1] for r in cur.execute("PRAGMA table_info(manuals)").fetchall()}
    if "platform" not in m_cols:
        cur.execute("ALTER TABLE manuals ADD COLUMN platform TEXT NOT NULL DEFAULT 'ps2'")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_games_plat_norm ON games(platform, norm_name)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_manuals_plat_norm ON manuals(platform, norm_title)")
    con.commit()
    con.close()


def get_db_stats(db_path: str) -> dict:
    if not os.path.isfile(db_path):
        return {
            "ready": False,
            "ps2_games": 0,
            "ps1_games": 0,
            "artworks": 0,
            "manuals": 0,
            "ps2_manuals": 0,
            "ps1_manuals": 0,
        }
    init_db(db_path)
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    try:
        g_ps2 = cur.execute("SELECT COUNT(*) FROM games WHERE platform = 'ps2'").fetchone()[0]
        g_ps1 = cur.execute("SELECT COUNT(*) FROM games WHERE platform = 'ps1'").fetchone()[0]
        im = cur.execute("SELECT COUNT(*) FROM images").fetchone()[0]
        m_ps2 = cur.execute("SELECT COUNT(*) FROM manuals WHERE platform = 'ps2'").fetchone()[0]
        m_ps1 = cur.execute("SELECT COUNT(*) FROM manuals WHERE platform = 'ps1'").fetchone()[0]
    except Exception:
        g_ps2 = g_ps1 = im = m_ps2 = m_ps1 = 0
    con.close()
    return {
        "ready": (g_ps2 + g_ps1) > 0,
        "ps2_games": g_ps2,
        "ps1_games": g_ps1,
        "artworks": im,
        "manuals": m_ps2 + m_ps1,
        "ps2_manuals": m_ps2,
        "ps1_manuals": m_ps1,
    }


def _scrape_vgm_manuals(base_url: str, pages: list, platform: str) -> dict:
    pdf_urls = {}
    for page_url in pages:
        try:
            req = urllib.request.Request(page_url, headers=HDR)
            with urllib.request.urlopen(req, timeout=30) as r:
                html = r.read().decode("utf-8", "ignore")
            for href in re.findall(r'href=["\']([^"\']+\.pdf)["\']', html, re.I):
                full_url = href if href.startswith("http") else (base_url + href.lstrip("/"))
                base = urllib.parse.unquote(os.path.basename(urllib.parse.urlparse(full_url).path))
                title = re.sub(r"\.pdf$", "", base, flags=re.I).strip()
                tlow = title.lower()
                reg = "USA" if "(usa)" in tlow else ("EUR" if "(europe)" in tlow else ("JPN" if "(japan)" in tlow else ""))
                pdf_urls[full_url] = (platform, title, norm(clean_game_query(title) or title), full_url, reg)
            if len(pdf_urls) > 400:
                break
        except Exception:
            continue
    return pdf_urls


def update_databases(db_path: str, zip_cache_path: str, progress_cb=None):
    init_db(db_path)

    # 1. Reuse existing Metadata.zip if available, otherwise download
    use_zip = zip_cache_path
    if not (os.path.isfile(use_zip) and os.path.getsize(use_zip) > 50_000_000):
        for cand in KNOWN_CACHED_ZIPS:
            if os.path.isfile(cand) and os.path.getsize(cand) > 50_000_000:
                use_zip = cand
                break

    if not (os.path.isfile(use_zip) and os.path.getsize(use_zip) > 50_000_000):
        if progress_cb:
            progress_cb(5, "Baixando LaunchBox Metadata.zip (~112 MB)...")
        os.makedirs(os.path.dirname(zip_cache_path), exist_ok=True)
        req = urllib.request.Request(LB_URL, headers=HDR)
        with urllib.request.urlopen(req, timeout=240) as r, open(zip_cache_path, "wb") as out:
            total = int(r.headers.get("Content-Length") or 112_000_000)
            done = 0
            while True:
                chunk = r.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                done += len(chunk)
                if progress_cb:
                    pct = 5 + int(35 * min(1.0, done / total))
                    progress_cb(pct, f"Baixando LaunchBox Metadata.zip ({done // (1024*1024)} / {total // (1024*1024)} MB)...")
        use_zip = zip_cache_path

    if progress_cb:
        progress_cb(42, "Indexando jogos de PlayStation 2 e PlayStation 1 do LaunchBox...")

    tracked_ids = set()
    games_rows = []
    alt_rows = []
    img_rows = []
    ps2_cnt = 0
    ps1_cnt = 0

    with zipfile.ZipFile(use_zip, "r") as z:
        with z.open("Metadata.xml") as f:
            for _, elem in ET.iterparse(f, events=("end",)):
                tag = elem.tag
                if tag == "Game":
                    plat_raw = (elem.findtext("Platform") or "").strip().lower()
                    plat = ""
                    if plat_raw == "sony playstation 2" or "playstation 2" in plat_raw:
                        plat = "ps2"
                    elif plat_raw in ("sony playstation", "playstation"):
                        plat = "ps1"
                    if plat:
                        db_id = (elem.findtext("DatabaseID") or "").strip()
                        name = (elem.findtext("Name") or "").strip()
                        if db_id and name:
                            tracked_ids.add(db_id)
                            if plat == "ps2":
                                ps2_cnt += 1
                            else:
                                ps1_cnt += 1
                            rel = (elem.findtext("ReleaseDate") or "")[:4]
                            dev = (elem.findtext("Developer") or "").strip()
                            pub = (elem.findtext("Publisher") or "").strip()
                            gen = (elem.findtext("Genres") or "").strip()
                            ov = (elem.findtext("Overview") or "").strip()
                            games_rows.append((db_id, plat, name, norm(name), rel, dev, pub, gen, ov))
                    elem.clear()
                elif tag == "GameAlternateName":
                    db_id = (elem.findtext("DatabaseID") or "").strip()
                    if db_id in tracked_ids:
                        an = (elem.findtext("AlternateName") or "").strip()
                        if an:
                            alt_rows.append((db_id, an, norm(an)))
                    elem.clear()
                elif tag == "GameImage":
                    db_id = (elem.findtext("DatabaseID") or "").strip()
                    if db_id in tracked_ids:
                        itype = (elem.findtext("Type") or "").strip()
                        fname = (elem.findtext("FileName") or "").strip()
                        reg = (elem.findtext("Region") or "").strip()
                        if itype in TYPE_TO_SLOT and fname:
                            img_rows.append((db_id, TYPE_TO_SLOT[itype], fname, reg))
                    elem.clear()
                elif tag in ("PlatformAlternateName", "Emulator", "EmulatorPlatform", "MameFile"):
                    elem.clear()

    if progress_cb:
        progress_cb(72, f"Salvando {ps2_cnt} PS2 + {ps1_cnt} PS1 e {len(img_rows)} artes no banco local...")

    con = sqlite3.connect(db_path)
    cur = con.cursor()
    cur.execute("DELETE FROM games")
    cur.execute("DELETE FROM alt_names")
    cur.execute("DELETE FROM images")
    cur.executemany("INSERT OR REPLACE INTO games(db_id, platform, name, norm_name, release_year, developer, publisher, genres, overview) VALUES (?,?,?,?,?,?,?,?,?)", games_rows)
    cur.executemany("INSERT INTO alt_names VALUES (?,?,?)", alt_rows)
    cur.executemany("INSERT INTO images(db_id, slot, filename, region) VALUES (?,?,?,?)", img_rows)
    con.commit()

    # 2. Index VideoGameManual.com PS2 PDFs
    if progress_cb:
        progress_cb(82, "Indexando manuais PS2 de videogamemanual.com/PS2/...")
    ps2_pdfs = _scrape_vgm_manuals(VGM_PS2_BASE, [VGM_PS2_BASE, VGM_PS2_BASE + "1.htm"], "ps2")

    # 3. Index VideoGameManual.com PS1 PDFs
    if progress_cb:
        progress_cb(90, "Indexando manuais PS1 de videogamemanual.com/ps1/index.html...")
    ps1_pdfs = _scrape_vgm_manuals(VGM_PS1_BASE, [VGM_PS1_BASE + "index.html", VGM_PS1_BASE], "ps1")

    all_pdfs = list(ps2_pdfs.values()) + list(ps1_pdfs.values())
    if all_pdfs:
        cur.execute("DELETE FROM manuals")
        cur.executemany(
            "INSERT OR IGNORE INTO manuals(platform, title, norm_title, url, region) VALUES (?,?,?,?,?)",
            all_pdfs,
        )
        con.commit()

    con.close()
    if progress_cb:
        progress_cb(
            100,
            f"Banco atualizado: {ps2_cnt} PS2 + {ps1_cnt} PS1, {len(img_rows)} artes, {len(ps2_pdfs)}+{len(ps1_pdfs)} manuais PDF!",
        )
    return get_db_stats(db_path)


TITLE_OVERRIDES = {
    ("ps2", "capcomvssnk2"): "Capcom vs. SNK 2: Mark of the Millennium 2001",
    ("ps2", "capcomvssnk2pro"): "Capcom vs. SNK 2: Mark of the Millennium 2001",
}


def search_launchbox_game(db_path: str, query: str, platform: str = "ps2") -> dict:
    if not os.path.isfile(db_path) or not query:
        return {}
    plat = norm_platform(platform)
    clean_q = clean_game_query(query)
    nq = norm(clean_q)
    if not nq:
        return {}
    if (plat, nq) in TITLE_OVERRIDES:
        clean_q = TITLE_OVERRIDES[(plat, nq)]
        nq = norm(clean_q)

    con = sqlite3.connect(db_path)
    cur = con.cursor()

    plat_filter = "" if plat == "all" else " AND platform = ?"
    plat_args = () if plat == "all" else (plat,)

    # 1. Exact match on games or alt_names (scoped to platform)
    row = cur.execute(
        f"SELECT db_id, name, release_year, developer, publisher, genres, overview, platform FROM games WHERE norm_name = ?{plat_filter} LIMIT 1",
        (nq,) + plat_args,
    ).fetchone()
    if not row:
        if plat == "all":
            arow = cur.execute("SELECT db_id FROM alt_names WHERE norm_alt = ? LIMIT 1", (nq,)).fetchone()
        else:
            arow = cur.execute(
                "SELECT a.db_id FROM alt_names a JOIN games g ON g.db_id = a.db_id WHERE a.norm_alt = ? AND g.platform = ? LIMIT 1",
                (nq, plat),
            ).fetchone()
        if arow:
            row = cur.execute(
                "SELECT db_id, name, release_year, developer, publisher, genres, overview, platform FROM games WHERE db_id = ?",
                (arow[0],),
            ).fetchone()

    # 2. Substring / fuzzy match across platform catalog + alt_names (~4.7k rows -> < 8ms!)
    if not row:
        if plat == "all":
            all_rows = cur.execute("SELECT db_id, name, norm_name, release_year, developer, publisher, genres, overview, platform FROM games").fetchall()
            alt_all = cur.execute("SELECT db_id, alt_name, norm_alt FROM alt_names").fetchall()
        else:
            all_rows = cur.execute(
                "SELECT db_id, name, norm_name, release_year, developer, publisher, genres, overview, platform FROM games WHERE platform = ?",
                (plat,),
            ).fetchall()
            alt_all = cur.execute(
                "SELECT a.db_id, a.alt_name, a.norm_alt FROM alt_names a JOIN games g ON g.db_id = a.db_id WHERE g.platform = ?",
                (plat,),
            ).fetchall()
        cov_ids = {r[0] for r in cur.execute("SELECT DISTINCT db_id FROM images WHERE slot = 'COV'").fetchall()}
        by_id = {r[0]: r for r in all_rows}

        def score_norm(a, b, db_id_cand):
            if a == b:
                base = 1.0
            elif a in b:
                base = 0.88 + 0.06 * (len(a) / max(len(b), 1))
            elif b in a and len(b) >= 6:
                base = 0.80 + 0.06 * (len(b) / max(len(a), 1))
            else:
                base = SequenceMatcher(None, a, b).ratio()
            # Prefer complete official releases (with Box - Front) over incomplete fan hacks/demos
            if db_id_cand in cov_ids:
                base += 0.04
            return base

        best_score = 0.0
        best = None
        for r in all_rows:
            s = score_norm(nq, r[2], r[0])
            if s > best_score:
                best_score = s
                best = r
        for db_id_a, _an, na in alt_all:
            if not na or db_id_a not in by_id:
                continue
            s = score_norm(nq, na, db_id_a)
            if s > best_score:
                best_score = s
                best = by_id[db_id_a]
        if best and best_score >= 0.65:
            row = (best[0], best[1], best[3], best[4], best[5], best[6], best[7], best[8])

    if not row:
        con.close()
        return {}

    db_id = row[0]
    imgs = cur.execute("SELECT slot, filename, region FROM images WHERE db_id = ?", (db_id,)).fetchall()
    alt_names = [a[0] for a in cur.execute("SELECT alt_name FROM alt_names WHERE db_id = ?", (db_id,)).fetchall()]
    con.close()

    by_slot = {"BG": [], "LGO": [], "COV": [], "COV2": [], "LAB": [], "ICO": []}
    bg_title = []
    bg_gameplay = []
    for slot, fname, reg in imgs:
        is_us = 1 if (not reg or "north america" in reg.lower() or "united states" in reg.lower()) else 0
        url = "https://images.launchbox-app.com/" + urllib.parse.quote(fname)
        entry = {"filename": fname, "url": url, "region": reg or "World", "prio": is_us}
        if slot == "BG_TITLE":
            entry["region"] = (reg or "World") + " · Title"
            bg_title.append(entry)
        elif slot == "BG_GAMEPLAY":
            entry["region"] = (reg or "World") + " · Gameplay"
            bg_gameplay.append(entry)
        elif slot in by_slot:
            by_slot[slot].append(entry)

    for k in by_slot:
        by_slot[k].sort(key=lambda x: -x["prio"])
    bg_title.sort(key=lambda x: -x["prio"])
    bg_gameplay.sort(key=lambda x: -x["prio"])

    # BG fallback order: Fanart - Background -> Screenshot - Game Title -> Screenshot - Gameplay
    by_slot["BG"] = by_slot["BG"] + bg_title + bg_gameplay
    # OPL / Ouroboros Screenshots (SCR = Gameplay/Title #1, SCR2 = Gameplay/Title #2)
    scr_all = bg_gameplay + bg_title
    by_slot["SCR"] = scr_all
    by_slot["SCR2"] = (scr_all[1:] + scr_all[:1]) if len(scr_all) > 1 else scr_all

    return {
        "db_id": db_id,
        "platform": row[7],
        "name": row[1],
        "alt_names": alt_names,
        "release_year": row[2],
        "developer": row[3],
        "publisher": row[4],
        "genres": row[5],
        "overview": row[6],
        "candidates": by_slot,
    }


def search_vgm_manuals(db_path: str, query: str, platform: str = "ps2", limit: int = 8) -> list:
    if not os.path.isfile(db_path) or not query:
        return []
    plat = norm_platform(platform)
    clean_q = clean_game_query(query)
    nq = norm(clean_q)
    if not nq:
        return []

    con = sqlite3.connect(db_path)
    if plat == "all":
        rows = con.execute("SELECT title, norm_title, url, region, platform FROM manuals").fetchall()
    else:
        rows = con.execute(
            "SELECT title, norm_title, url, region, platform FROM manuals WHERE platform = ?",
            (plat,),
        ).fetchall()
    con.close()

    scored = []
    for title, nt, url, reg, mplat in rows:
        # Strip parenthetical region/edition tags like (USA), (GH), (LB), (CE) for clean comparison
        nt_clean = norm(clean_game_query(title)) or re.sub(r"(usa|europe|japan|gh|lb|ce)$", "", nt)
        if not nt_clean:
            continue
        if nq == nt_clean:
            s = 1.0
        elif nq in nt_clean:
            s = 0.88 + 0.08 * (len(nq) / max(len(nt_clean), 1))
        elif nt_clean in nq and len(nt_clean) >= 6:
            s = 0.82
        else:
            s = SequenceMatcher(None, nq, nt_clean).ratio()
        if s >= 0.56:
            bonus = 0.03 if reg == "USA" else 0.0
            # Slightly prefer standard black-label over GH/LB/CE when tied
            if "(gh)" not in title.lower() and "(lb)" not in title.lower():
                bonus += 0.005
            scored.append((s + bonus, {
                "title": title,
                "url": url,
                "region": reg or mplat.upper(),
                "source": "VideoGameManual",
                "score": round(s, 2),
            }))

    scored.sort(key=lambda x: -x[0])
    return [x[1] for x in scored[:limit]]


_ARCHIVE_CACHE = {}
_ARCHIVE_SKIP_IDS = {
    "kirklands-manual-labor-sony-playstation-2-usa-4k-version",
    "sony-playstation-2-manuals",
    "kirklands-manual-labor-sony-playstation-usa-4k-version",
    "sony-playstation-manuals",
}


def search_archive_org_manuals(query: str, platform: str = "ps2", limit: int = 5) -> list:
    if not query:
        return []
    plat = norm_platform(platform)
    clean_q = clean_game_query(query)
    clean_q = re.sub(r"[^a-zA-Z0-9\s]+", " ", clean_q).strip()
    words = [w for w in clean_q.split() if len(w) >= 2]
    if not words:
        return []

    cache_key = (plat, norm(clean_q))
    if cache_key in _ARCHIVE_CACHE:
        return _ARCHIVE_CACHE[cache_key][:limit]

    terms = " AND ".join(words[:6])
    if plat == "ps1":
        lucene = (
            f'("PlayStation" OR "PS1" OR "PSX") AND "Manual" AND ({terms}) '
            f'NOT "PlayStation 2" NOT "PS2" NOT "PlayStation 3" NOT "PS3" '
            f'NOT "Service Manual" NOT "Repair" NOT "SCPH"'
        )
    else:
        lucene = f'("PlayStation 2" OR "PS2") AND "Manual" AND ({terms}) NOT "Service Manual" NOT "Repair" NOT "SCPH"'

    params = urllib.parse.urlencode({
        "q": lucene,
        "fl[]": ["identifier", "title"],
        "rows": str(max(limit * 2, 8)),
        "output": "json",
    }, doseq=True)
    search_url = f"https://archive.org/advancedsearch.php?{params}"

    results = []
    try:
        req = urllib.request.Request(search_url, headers=HDR)
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read().decode("utf-8", "ignore"))
        docs = data.get("response", {}).get("docs", [])
    except Exception:
        return []

    nq = norm(clean_q)
    for doc in docs:
        if len(results) >= limit:
            break
        ident = (doc.get("identifier") or "").strip()
        title = (doc.get("title") or ident).strip()
        if isinstance(title, list):
            title = title[0] if title else ident
        if not ident or ident.lower() in _ARCHIVE_SKIP_IDS or "kirkland" in ident.lower():
            continue

        nt = norm(title)
        score = SequenceMatcher(None, nq, nt).ratio()
        if nq in nt or all(w.lower() in title.lower() for w in words[:3]):
            score = max(score, 0.85)
        if score < 0.45:
            continue

        try:
            meta_url = f"https://archive.org/metadata/{urllib.parse.quote(ident)}/files"
            req = urllib.request.Request(meta_url, headers=HDR)
            with urllib.request.urlopen(req, timeout=6) as r:
                meta = json.loads(r.read().decode("utf-8", "ignore"))
            files = meta.get("result") or []
            pdfs = [
                f for f in files
                if isinstance(f, dict) and str(f.get("name", "")).lower().endswith(".pdf")
            ]
            if not pdfs:
                continue
            pdfs.sort(key=lambda f: (
                0 if f.get("source") == "original" else 1,
                1 if "_text.pdf" in f.get("name", "").lower() else 0,
                -int(f.get("size") or 0),
            ))
            best_pdf = pdfs[0]["name"]
            pdf_url = f"https://archive.org/download/{urllib.parse.quote(ident)}/{urllib.parse.quote(best_pdf)}"
            results.append({
                "title": title,
                "url": pdf_url,
                "region": "PS1" if plat == "ps1" else "PS2",
                "source": "Archive.org",
                "score": round(score, 2),
            })
        except Exception:
            continue

    _ARCHIVE_CACHE[cache_key] = results
    return results[:limit]


_GDB_CACHE = {}


def _gdb_slugify(s: str) -> str:
    s = clean_game_query(s)
    s = s.replace("&", " and ")
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return s


def search_gamesdatabase_manuals(query: str, platform: str = "ps2", limit: int = 3) -> list:
    if not query:
        return []
    plat = norm_platform(platform)
    clean_q = clean_game_query(query)
    cache_key = (plat, norm(clean_q))
    if not cache_key[1]:
        return []
    if cache_key in _GDB_CACHE:
        return _GDB_CACHE[cache_key][:limit]

    base_slug = _gdb_slugify(clean_q)
    slugs = []
    if base_slug:
        slugs.append(base_slug)
    swaps = [
        (r"-iii\b", "-3"), (r"-3\b", "-iii"),
        (r"-ii\b", "-2"), (r"-2\b", "-ii"),
        (r"-iv\b", "-4"), (r"-4\b", "-iv"),
        (r"-vii\b", "-7"), (r"-7\b", "-vii"),
        (r"-viii\b", "-8"), (r"-8\b", "-viii"),
        (r"-ix\b", "-9"), (r"-9\b", "-ix"),
    ]
    for pat, rep in swaps:
        alt = re.sub(pat, rep, base_slug)
        if alt and alt not in slugs:
            slugs.append(alt)
    if ":" in clean_q:
        short_slug = _gdb_slugify(clean_q.split(":", 1)[0])
        if short_slug and short_slug not in slugs:
            slugs.append(short_slug)

    results = []
    seen_urls = set()
    gdb_hdr = dict(HDR)
    gdb_hdr["Referer"] = "https://www.gamesdatabase.org/"

    if plat == "ps1":
        sys_slug = "sony-playstation"
        pdf_re = r'["\']([^"\']*Media/SYSTEM/Sony_Playstation/[^"\']*Manual[^"\']*\.pdf)["\']'
        reg_lbl = "PS1"
    else:
        sys_slug = "sony-playstation-2"
        pdf_re = r'["\']([^"\']*Media/SYSTEM/Sony_Playstation_2[^"\']*Manual[^"\']*\.pdf)["\']'
        reg_lbl = "PS2"

    for slug in slugs[:3]:
        if len(results) >= limit:
            break
        page_url = f"https://www.gamesdatabase.org/game/{sys_slug}/{slug}"
        try:
            req = urllib.request.Request(page_url, headers=gdb_hdr)
            with urllib.request.urlopen(req, timeout=7) as r:
                html = r.read().decode("utf-8", "ignore")
            if "game not found" in html[:1500].lower():
                continue
            tm = re.search(r"<title>\s*(.*?)\s*</title>", html, re.I | re.S)
            page_title = tm.group(1).split(" - ")[0].strip() if tm else clean_q
            pdfs = re.findall(pdf_re, html, re.I)
            for p in pdfs:
                clean_p = re.sub(r"/{2,}", "/", p.strip())
                full_url = clean_p if clean_p.startswith("http") else ("https://www.gamesdatabase.org/" + clean_p.lstrip("/"))
                if full_url in seen_urls:
                    continue
                seen_urls.add(full_url)
                results.append({
                    "title": f"{page_title} (Manual)",
                    "url": full_url,
                    "region": reg_lbl,
                    "source": "GamesDatabase",
                    "score": 0.90,
                })
                if len(results) >= limit:
                    break
            if results:
                break
        except Exception:
            continue

    _GDB_CACHE[cache_key] = results
    return results[:limit]


_ROMAN_NUMS = {"ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6", "vii": "7", "viii": "8", "ix": "9"}


def _extract_sequel_nums(title: str) -> set:
    clean = clean_game_query(title).lower()
    clean = re.sub(r"\b(playstation\s*[12]|ps[12x])\b", " ", clean)
    tokens = re.findall(r"\b([2-9]|1[0-5]|ii|iii|iv|vi|vii|viii|ix)\b", clean)
    return {_ROMAN_NUMS.get(t, t) for t in tokens}


def _same_sequel(q_title: str, cand_title: str) -> bool:
    qn = _extract_sequel_nums(q_title)
    cn = _extract_sequel_nums(cand_title)
    if qn and cn and qn != cn:
        return False
    if (not qn) and cn:
        return False
    return True


def get_same_game_titles(db_path: str, query: str, lb: dict = None, platform: str = "ps2") -> list:
    """Return deduplicated official alternate titles for the EXACT SAME game (same LaunchBox db_id & platform)."""
    clean_q = clean_game_query(query)
    titles = []
    seen = set()

    def add_t(t):
        t = re.sub(r"\s+", " ", (t or "")).strip()
        if not t:
            return
        if not re.search(r"[a-zA-Z]{2,}", t):
            return
        k = norm(t)
        if k and k not in seen:
            seen.add(k)
            titles.append(t)

    add_t(clean_q)
    if lb is None and db_path and clean_q:
        lb = search_launchbox_game(db_path, clean_q, platform=platform)
    if lb:
        add_t(lb.get("name", ""))
        for an in lb.get("alt_names", []) or []:
            add_t(an)
    return titles


def search_all_manuals_for_game(
    db_path: str,
    query: str,
    lb: dict = None,
    stop_on_first_good: bool = False,
    platform: str = "ps2",
) -> list:
    """Search VGM, GamesDatabase, and Archive.org using the game's title AND official LaunchBox alternate titles for the SAME game."""
    plat = norm_platform(platform)
    titles = get_same_game_titles(db_path, query, lb=lb, platform=plat)
    if not titles:
        return []

    by_url = {}

    def merge(items, used_title):
        for it in items:
            if not _same_sequel(used_title, it.get("title", "")):
                continue
            u = it.get("url")
            if not u:
                continue
            entry = dict(it)
            if norm(used_title) != norm(titles[0]):
                entry["matched_as"] = used_title
            if u not in by_url or entry.get("score", 0) > by_url[u].get("score", 0):
                by_url[u] = entry

    # 1. VideoGameManual (instant local SQLite across all same-game alternate titles)
    for t in titles[:6]:
        merge(search_vgm_manuals(db_path, t, platform=plat, limit=6), t)
    if stop_on_first_good and any(x.get("score", 0) >= 0.80 for x in by_url.values()):
        return sorted(by_url.values(), key=lambda x: -x.get("score", 0))

    # 2. GamesDatabase.org (try primary + official alt titles of the same game until found)
    gdb_found = False
    for t in titles[:4]:
        res = search_gamesdatabase_manuals(t, platform=plat, limit=2)
        if res:
            merge(res, t)
            gdb_found = True
            break
    if stop_on_first_good and gdb_found:
        return sorted(by_url.values(), key=lambda x: -x.get("score", 0))

    # 3. Archive.org (try primary + official alt titles of the same game until found)
    for t in titles[:3]:
        res = search_archive_org_manuals(t, platform=plat, limit=4)
        if res:
            merge(res, t)
            if any(x.get("score", 0) >= 0.78 for x in res):
                break

    return sorted(by_url.values(), key=lambda x: -x.get("score", 0))


def autocomplete_games(db_path: str, query: str, platform: str = "ps2", limit: int = 12) -> list:
    """Fast live autocomplete across PS2 or PS1 games and official alt_names in LaunchBox SQLite."""
    if not os.path.isfile(db_path) or not query or len(query.strip()) < 2:
        return []
    plat = norm_platform(platform)
    clean_q = clean_game_query(query)
    nq = norm(clean_q)
    words = [w.lower() for w in re.findall(r"[a-zA-Z0-9]+", clean_q) if len(w) >= 1]
    if not nq:
        return []

    con = sqlite3.connect(db_path)
    cur = con.cursor()
    if plat == "all":
        games = cur.execute("SELECT db_id, name, norm_name, release_year, platform FROM games").fetchall()
        alts = cur.execute("SELECT db_id, alt_name, norm_alt FROM alt_names").fetchall()
    else:
        games = cur.execute(
            "SELECT db_id, name, norm_name, release_year, platform FROM games WHERE platform = ?",
            (plat,),
        ).fetchall()
        alts = cur.execute(
            "SELECT a.db_id, a.alt_name, a.norm_alt FROM alt_names a JOIN games g ON g.db_id = a.db_id WHERE g.platform = ?",
            (plat,),
        ).fetchall()
    art_counts = dict(cur.execute("SELECT db_id, COUNT(DISTINCT slot) FROM images GROUP BY db_id").fetchall())
    con.close()

    by_id = {g[0]: g for g in games}
    best_by_id = {}

    def consider(db_id, name, nname, year, gplat, score, matched_alt=""):
        ac = art_counts.get(db_id, 0)
        total_score = score + min(ac, 6) * 0.008
        prev = best_by_id.get(db_id)
        if not prev or total_score > prev[0]:
            best_by_id[db_id] = (total_score, {
                "db_id": db_id,
                "platform": gplat,
                "name": name,
                "release_year": year or "",
                "art_count": min(ac, 6),
                "matched_alt": matched_alt,
            })

    for db_id, name, nname, year, gplat in games:
        lname = name.lower()
        if nname == nq:
            consider(db_id, name, nname, year, gplat, 1.20)
        elif nname.startswith(nq):
            consider(db_id, name, nname, year, gplat, 1.05 + 0.05 * (len(nq) / max(len(nname), 1)))
        elif words and all(w in lname for w in words):
            consider(db_id, name, nname, year, gplat, 0.96 + 0.04 * (len(nq) / max(len(nname), 1)))
        elif nq in nname:
            consider(db_id, name, nname, year, gplat, 0.90 + 0.04 * (len(nq) / max(len(nname), 1)))
        elif len(nq) >= 4:
            r = SequenceMatcher(None, nq, nname).ratio()
            if r >= 0.62:
                consider(db_id, name, nname, year, gplat, r)

    for db_id, aname, nalt in alts:
        if db_id not in by_id or not nalt:
            continue
        _, name, nname, year, gplat = by_id[db_id]
        laname = aname.lower()
        if nalt == nq:
            consider(db_id, name, nname, year, gplat, 1.18, aname)
        elif nalt.startswith(nq):
            consider(db_id, name, nname, year, gplat, 1.02, aname)
        elif words and all(w in laname for w in words):
            consider(db_id, name, nname, year, gplat, 0.94, aname)
        elif nq in nalt:
            consider(db_id, name, nname, year, gplat, 0.88, aname)

    ranked = sorted(best_by_id.values(), key=lambda x: -x[0])
    return [x[1] for x in ranked[:limit]]


def autocomplete_ps2_games(db_path: str, query: str, limit: int = 12) -> list:
    return autocomplete_games(db_path, query, platform="ps2", limit=limit)
