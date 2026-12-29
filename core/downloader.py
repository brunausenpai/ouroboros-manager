import io
import os
import re
import urllib.parse
import urllib.request
from PIL import Image, ImageOps

HDR = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}

PROFILES = {
    "ps2": {
        "BG":   ((640, 480), True,  ".png"),
        "LGO":  ((512, 256), False, ".png"),
        "ICO":  ((256, 256), False, ".png"),
        "COV":  ((256, 360), False, ".png"),
        "COV2": ((256, 360), False, ".png"),
        "LAB":  ((48,  360), False, ".png"),
        "SCR":  ((320, 240), True,  ".png"),
        "SCR2": ((320, 240), True,  ".png"),
    },
    "hd": {
        "BG":   ((1280, 720), True,  ".png"),
        "LGO":  ((800,  400), False, ".png"),
        "ICO":  ((512,  512), False, ".png"),
        "COV":  ((512,  720), False, ".png"),
        "COV2": ((512,  720), False, ".png"),
        "LAB":  ((96,   720), False, ".png"),
        "SCR":  ((640,  480), True,  ".png"),
        "SCR2": ((640,  480), True,  ".png"),
    },
}

# Authentic 1:1 square PS1 CD Jewel Case proportions (matches Ouroboros Loader keepcase_box3d.c)
PS1_JEWEL_OVERRIDES = {
    "ps2": {
        "COV":  ((256, 256), False, ".png"),
        "COV2": ((256, 256), False, ".png"),
        "LAB":  ((48,  256), False, ".png"),
    },
    "hd": {
        "COV":  ((512, 512), False, ".png"),
        "COV2": ((512, 512), False, ".png"),
        "LAB":  ((96,  512), False, ".png"),
    },
}


def http_get_bytes(url: str, timeout: int = 45) -> bytes:
    safe_url = urllib.parse.quote(url, safe=":/?=&%")
    hdr = dict(HDR)
    if "gamesdatabase.org" in url.lower():
        hdr["Referer"] = "https://www.gamesdatabase.org/"
    req = urllib.request.Request(safe_url, headers=hdr)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


NON_PNG_ART_RE = re.compile(r"^(.+?)_(BG|LGO|COV|COV2|LAB|ICO|SCR|SCR2)\.(jpg|jpeg|webp|bmp)$", re.IGNORECASE)
_ART_NORM_CACHE = {}


def normalize_art_dir_to_png(art_dir: str, force: bool = False) -> dict:
    """Automatically detect non-PNG artworks in ART/ and convert them to PNG (removing conflicting JPGs)."""
    converted = 0
    removed_dups = 0
    if not art_dir or not os.path.isdir(art_dir):
        return {"converted": 0, "removed_dups": 0}
    try:
        dir_mtime = os.stat(art_dir).st_mtime_ns
        if not force and _ART_NORM_CACHE.get(art_dir) == dir_mtime:
            return {"converted": 0, "removed_dups": 0}
        entries = list(os.listdir(art_dir))
    except Exception:
        return {"converted": 0, "removed_dups": 0}
    for fn in entries:
        m = NON_PNG_ART_RE.match(fn)
        if not m:
            continue
        gid, slot = m.group(1), m.group(2).upper()
        src = os.path.join(art_dir, fn)
        dst = os.path.join(art_dir, f"{gid}_{slot}.png")
        try:
            if os.path.isfile(dst) and os.path.getsize(dst) > 100:
                os.remove(src)
                removed_dups += 1
            else:
                with Image.open(src) as im:
                    out_im = im.convert("RGB") if slot in ("BG", "SCR", "SCR2") else im.convert("RGBA")
                    out_im.save(dst, "PNG", optimize=True)
                os.remove(src)
                converted += 1
        except Exception:
            continue
    try:
        _ART_NORM_CACHE[art_dir] = os.stat(art_dir).st_mtime_ns
    except Exception:
        pass
    return {"converted": converted, "removed_dups": removed_dups}


def remove_existing_slot_files(art_dir: str, game_id: str, slot: str):
    if not os.path.isdir(art_dir):
        return
    exts = ("pdf", "PDF") if slot == "MANUAL" else ("png", "jpg", "jpeg", "PNG", "JPG", "JPEG")
    for ext in exts:
        p = os.path.join(art_dir, f"{game_id}_{slot}.{ext}")
        if os.path.isfile(p):
            try:
                os.remove(p)
            except Exception:
                pass


def save_art_image_bytes(raw: bytes, art_dir: str, game_id: str, slot: str, profile: str = "ps2", platform: str = "ps2") -> str:
    os.makedirs(art_dir, exist_ok=True)
    prof_key = profile if profile in PROFILES else "ps2"
    spec_map = PROFILES[prof_key]
    if slot not in spec_map:
        raise ValueError(f"Slot desconhecido: {slot}")

    if (platform or "").lower() == "ps1" and slot in PS1_JEWEL_OVERRIDES[prof_key]:
        max_size, is_bg, fext = PS1_JEWEL_OVERRIDES[prof_key][slot]
    else:
        max_size, is_bg, fext = spec_map[slot]
    im = Image.open(io.BytesIO(raw))

    remove_existing_slot_files(art_dir, game_id, slot)
    out_path = os.path.join(art_dir, f"{game_id}_{slot}{fext}")

    if is_bg:
        im = im.convert("RGB")
        # Center-crop cleanly to target aspect ratio so 16:9 / 4:3 images never stretch or distort
        im = ImageOps.fit(im, max_size, method=Image.Resampling.LANCZOS)
        im.save(out_path, "PNG", optimize=True)
    else:
        im = im.convert("RGBA")
        im.thumbnail(max_size, Image.Resampling.LANCZOS)
        im.save(out_path, "PNG", optimize=True)
    return out_path


def download_art_image(url: str, art_dir: str, game_id: str, slot: str, profile: str = "ps2", platform: str = "ps2") -> str:
    raw = http_get_bytes(url, timeout=35)
    return save_art_image_bytes(raw, art_dir, game_id, slot, profile=profile, platform=platform)


def _extract_pdf_pages_as_rgb(pdf_bytes: bytes) -> list:
    pages = []
    for m in re.finditer(rb"<<([^>]{0,600}/Subtype\s*/Image[^>]{0,600})>>\s*stream\r?\n", pdf_bytes):
        dct = m.group(1)
        if b"/ImageMask" in dct:
            continue
        if b"JPXDecode" not in dct and b"DCTDecode" not in dct:
            continue
        lm = re.search(rb"/Length\s+(\d+)", dct)
        s_start = m.end()
        if lm:
            chunk = pdf_bytes[s_start : s_start + int(lm.group(1))]
        else:
            e_pos = pdf_bytes.find(b"endstream", s_start)
            if e_pos < 0:
                continue
            chunk = pdf_bytes[s_start:e_pos]
        try:
            im = Image.open(io.BytesIO(chunk)).convert("RGB")
            if im.width < 150 or im.height < 150:
                continue
            im.thumbnail((768, 1080), Image.Resampling.LANCZOS)
            pages.append(im)
        except Exception:
            continue
    return pages


def save_manual_pdf_bytes(raw: bytes, art_dir: str, game_id: str, convert_for_ps2: bool = True) -> dict:
    os.makedirs(art_dir, exist_ok=True)
    if raw[:4] != b"%PDF":
        raise ValueError("Arquivo selecionado não é um PDF válido.")

    remove_existing_slot_files(art_dir, game_id, "MANUAL")
    out_path = os.path.join(art_dir, f"{game_id}_MANUAL.pdf")

    # Always auto-convert to PS2-native baseline JPEG (DCTDecode) PDF for fast, guaranteed loading
    if convert_for_ps2:
        pages = _extract_pdf_pages_as_rgb(raw)
        if pages:
            pages[0].save(out_path, "PDF", save_all=True, append_images=pages[1:], quality=78)
            return {"path": out_path, "size": os.path.getsize(out_path), "pages": len(pages), "converted": True}

    with open(out_path, "wb") as f:
        f.write(raw)
    return {"path": out_path, "size": os.path.getsize(out_path), "pages": 0, "converted": False}


def download_manual_pdf(url: str, art_dir: str, game_id: str, convert_for_ps2: bool = True) -> dict:
    raw = http_get_bytes(url, timeout=90)
    return save_manual_pdf_bytes(raw, art_dir, game_id, convert_for_ps2=convert_for_ps2)


def read_opl_cfg(root_dir: str, game_id: str) -> dict:
    cfg_path = os.path.join(root_dir, "CFG", f"{game_id}.cfg")
    data = {}
    if not os.path.isfile(cfg_path):
        return data
    try:
        with open(cfg_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                data[k.strip()] = v.strip()
    except Exception:
        pass
    return data


def write_opl_cfg(root_dir: str, game_id: str, fields: dict) -> str:
    cfg_dir = os.path.join(root_dir, "CFG")
    os.makedirs(cfg_dir, exist_ok=True)
    cfg_path = os.path.join(cfg_dir, f"{game_id}.cfg")
    existing = read_opl_cfg(root_dir, game_id)
    for k, v in fields.items():
        if v is not None and str(v).strip() != "":
            existing[k] = str(v).replace("\r", " ").replace("\n", " ").strip()
    if "CfgVersion" not in existing:
        existing["CfgVersion"] = "8"
    with open(cfg_path, "w", encoding="utf-8") as f:
        for k, v in existing.items():
            f.write(f"{k}={v}\n")
    return cfg_path
