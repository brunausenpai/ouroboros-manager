import os
import re
import struct

BOOT2_RE = re.compile(rb"BOOT2?\s*=\s*cdrom0?:[\\/](?:[^;\r\n]*[\\/])?([A-Z0-9]{3,4}_[0-9]{3}\.[0-9]{2})", re.IGNORECASE)
GAME_ID_RE = re.compile(rb"(?:^|[^A-Z0-9_])((?:S[LC]|P[BAC]|T[CL]|ES|SI)[A-Z]{2}_[0-9]{3}\.[0-9]{2})(?:[^0-9]|$)")
PS1_GAME_ID_RE = re.compile(
    rb"(?:^|[^A-Z0-9_])((?:SLUS|SCUS|SLES|SCES|SLPS|SLPM|SCPS|PAPX|PCPX|PBPX|ESPM|SIPS|SCED|SLED)_[0-9]{3}\.[0-9]{2})(?:[^0-9]|$)",
    re.IGNORECASE,
)
FNAME_ID_RE = re.compile(r"^([A-Z]{4}_[0-9]{3}\.[0-9]{2})[.\s_-]+(.+)$", re.IGNORECASE)

VCD_HEADER_SIZE = 0x100000  # 1 MiB POPStarter VCD header
VCD_SECTOR_SIZE = 2352      # Raw CD-ROM sector size inside VCD

ART_SLOTS = {
    "BG":   ["png", "jpg", "jpeg"],
    "LGO":  ["png", "jpg", "jpeg"],
    "COV":  ["png", "jpg", "jpeg"],
    "COV2": ["png", "jpg", "jpeg"],
    "LAB":  ["png", "jpg", "jpeg"],
    "ICO":  ["png", "jpg", "jpeg"],
    "SCR":  ["png", "jpg", "jpeg"],
    "SCR2": ["png", "jpg", "jpeg"],
    "MANUAL": ["pdf"],
}


def lz4_block(src: bytes, dst_len: int) -> bytes:
    out = bytearray()
    i, n = 0, len(src)
    while i < n:
        tok = src[i]
        i += 1
        lit = tok >> 4
        if lit == 15:
            while i < n:
                b = src[i]
                i += 1
                lit += b
                if b != 255:
                    break
        out.extend(src[i : i + lit])
        i += lit
        if i + 2 > n:
            break
        off = src[i] | (src[i + 1] << 8)
        i += 2
        if off == 0 or off > len(out):
            break
        mlen = (tok & 15) + 4
        if (tok & 15) == 15:
            while i < n:
                b = src[i]
                i += 1
                mlen += b
                if b != 255:
                    break
        start = len(out) - off
        for k in range(mlen):
            out.append(out[start + k])
    return bytes(out[:dst_len])


def _read_zso_range(f, hdr_sz, blk_sz, align, offs, offset: int, length: int) -> bytes:
    if length <= 0:
        return b""
    out = bytearray()
    cur = offset
    end = offset + length
    num_blks = len(offs) - 1
    while cur < end:
        b = cur // blk_sz
        if b < 0 or b >= num_blks:
            break
        raw_o = offs[b]
        nxt_o = offs[b + 1]
        is_raw = (raw_o & 0x80000000) != 0
        o0 = (raw_o & 0x7FFFFFFF) << align
        o1 = (nxt_o & 0x7FFFFFFF) << align
        if o1 <= o0 or (o1 - o0) > blk_sz * 2:
            break
        f.seek(o0)
        chunk = f.read(o1 - o0)
        dec = chunk if is_raw else lz4_block(chunk, blk_sz)
        in_blk = cur % blk_sz
        take = min(end - cur, len(dec) - in_blk)
        if take <= 0:
            break
        out.extend(dec[in_blk : in_blk + take])
        cur += take
    return bytes(out)


def _extract_id_from_iso9660(read_fn) -> str:
    """Parse ISO9660 Primary Volume Descriptor -> Root Dir -> SYSTEM.CNF to get exact BOOT2 Game ID."""
    pvd = read_fn(16 * 2048, 2048)
    if len(pvd) < 190 or pvd[1:6] != b"CD001":
        return ""
    root_lba = struct.unpack("<I", pvd[158:162])[0]
    root_len = struct.unpack("<I", pvd[166:170])[0]
    if root_lba <= 0 or root_len <= 0 or root_len > 256 * 1024:
        return ""
    root_dir = read_fn(root_lba * 2048, root_len)
    pos = 0
    n = len(root_dir)
    while pos < n:
        rec_len = root_dir[pos]
        if rec_len == 0:
            # Advance to next 2048-byte sector boundary
            pos = ((pos // 2048) + 1) * 2048
            continue
        if pos + 33 > n:
            break
        name_len = root_dir[pos + 32]
        name = root_dir[pos + 33 : pos + 33 + name_len].decode("ascii", "ignore").upper()
        if name.startswith("SYSTEM.CNF"):
            cnf_lba = struct.unpack("<I", root_dir[pos + 2 : pos + 6])[0]
            cnf_len = min(struct.unpack("<I", root_dir[pos + 10 : pos + 14])[0], 4096)
            cnf = read_fn(cnf_lba * 2048, cnf_len)
            m = BOOT2_RE.search(cnf) or GAME_ID_RE.search(cnf)
            if m:
                return m.group(1).decode("ascii", "ignore").upper()
        pos += rec_len
    return ""


def extract_game_id_from_file(path: str) -> str:
    try:
        with open(path, "rb") as f:
            head = f.read(24)
            if len(head) >= 22 and head[:4] == b"ZISO":
                _, hdr_sz, total_bytes, blk_sz, _, align = struct.unpack("<4sIQIBB", head[:22])
                if blk_sz <= 0 or blk_sz > 1048576:
                    return ""
                num_blks = (total_bytes + blk_sz - 1) // blk_sz
                f.seek(hdr_sz)
                offs = struct.unpack(f"<{num_blks + 1}I", f.read((num_blks + 1) * 4))
                # 1. Exact ISO9660 SYSTEM.CNF lookup (works at any offset in the ZSO)
                gid = _extract_id_from_iso9660(lambda off, ln: _read_zso_range(f, hdr_sz, blk_sz, align, offs, off, ln))
                if gid:
                    return gid
                # 2. Fallback scan of first 600 blocks
                for b in range(min(num_blks, 600)):
                    dec = _read_zso_range(f, hdr_sz, blk_sz, align, offs, b * blk_sz, blk_sz)
                    m = BOOT2_RE.search(dec) or GAME_ID_RE.search(dec)
                    if m:
                        return m.group(1).decode("ascii", "ignore").upper()
            else:
                # 1. Exact ISO9660 SYSTEM.CNF lookup (works at any offset in a 4GB/8GB ISO)
                def _read_iso(off, ln):
                    f.seek(off)
                    return f.read(ln)
                gid = _extract_id_from_iso9660(_read_iso)
                if gid:
                    return gid
                # 2. Fallback scan of first 2 MB
                f.seek(0)
                data = f.read(2 * 1024 * 1024)
                m = BOOT2_RE.search(data) or GAME_ID_RE.search(data)
                if m:
                    return m.group(1).decode("ascii", "ignore").upper()
    except Exception:
        pass
    return ""


def _read_vcd_logical_range(f, offset: int, length: int, data_offset: int) -> bytes:
    """Read logical 2048-byte ISO9660 sectors from a POPStarter .VCD (1 MiB header + 2352-byte raw CD sectors)."""
    if length <= 0:
        return b""
    out = bytearray()
    cur = offset
    end = offset + length
    while cur < end:
        lba = cur // 2048
        in_sec = cur % 2048
        take = min(end - cur, 2048 - in_sec)
        phys = VCD_HEADER_SIZE + lba * VCD_SECTOR_SIZE + data_offset + in_sec
        f.seek(phys)
        chunk = f.read(take)
        if not chunk:
            break
        out.extend(chunk)
        cur += len(chunk)
    return bytes(out)


def extract_ps1_game_id_from_vcd(path: str) -> str:
    """Extract exact PS1 Disc Serial (e.g. SLUS_005.94) from a POPStarter .VCD image."""
    try:
        fsize = os.path.getsize(path)
        if fsize < VCD_HEADER_SIZE + 17 * VCD_SECTOR_SIZE:
            return ""
        with open(path, "rb") as f:
            # 1. Exact ISO9660 SYSTEM.CNF lookup (Mode 2 Form 1 = +24, Mode 1 = +16)
            for data_off in (24, 16):
                pvd = _read_vcd_logical_range(f, 16 * 2048, 2048, data_off)
                if len(pvd) >= 6 and pvd[1:6] == b"CD001":
                    gid = _extract_id_from_iso9660(
                        lambda off, ln, _do=data_off: _read_vcd_logical_range(f, off, ln, _do)
                    )
                    if gid:
                        return gid
                    break
            # 2. Fast raw probe around 0x109300 (matches Ouroboros Loader popssupport.c)
            f.seek(0x109300)
            chunk = f.read(256 * 1024)
            m = BOOT2_RE.search(chunk) or PS1_GAME_ID_RE.search(chunk)
            if m:
                return m.group(1).decode("ascii", "ignore").upper()
    except Exception:
        pass
    return ""


def _read_pops_ids_cfg(pops_dir: str) -> dict:
    """Read optional POPS/pops_ids.cfg cache created by Ouroboros Loader."""
    cfg_path = os.path.join(pops_dir, "pops_ids.cfg")
    cache = {}
    if not os.path.isfile(cfg_path):
        return cache
    try:
        with open(cfg_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().upper()
                if k and re.match(r"^[A-Z]{4}_[0-9]{3}\.[0-9]{2}$", v):
                    cache[k] = v
    except Exception:
        pass
    return cache


def _write_pops_ids_cfg(pops_dir: str, mapping: dict):
    if not mapping or not os.path.isdir(pops_dir):
        return
    cfg_path = os.path.join(pops_dir, "pops_ids.cfg")
    existing = _read_pops_ids_cfg(pops_dir)
    existing.update(mapping)
    try:
        with open(cfg_path, "w", encoding="utf-8") as f:
            for k, v in sorted(existing.items()):
                f.write(f"{k}={v}\n")
    except Exception:
        pass


def clean_title_from_filename(filename: str):
    base = os.path.splitext(filename)[0].strip()
    m = FNAME_ID_RE.match(base)
    if m:
        return m.group(1).upper(), m.group(2).strip()
    return "", base


def find_existing_art(art_dir: str, game_id: str) -> dict:
    found = {}
    if not game_id or not os.path.isdir(art_dir):
        return found
    for slot, exts in ART_SLOTS.items():
        for ext in exts:
            for e_var in (ext, ext.upper()):
                fname = f"{game_id}_{slot}.{e_var}"
                fpath = os.path.join(art_dir, fname)
                if os.path.isfile(fpath) and os.path.getsize(fpath) > 100:
                    found[slot] = {
                        "filename": fname,
                        "size": os.path.getsize(fpath),
                    }
                    break
            if slot in found:
                break
    return found


_GAME_ID_CACHE = {}


def _cached_extract_game_id(path: str, size_bytes: int, mtime_ns: int, is_vcd: bool = False) -> str:
    key = (path, size_bytes, mtime_ns, is_vcd)
    if key in _GAME_ID_CACHE:
        return _GAME_ID_CACHE[key]
    gid = extract_ps1_game_id_from_vcd(path) if is_vcd else extract_game_id_from_file(path)
    _GAME_ID_CACHE[key] = gid
    return gid


def scan_ps2_folder(root_dir: str) -> list:
    """Scan PS2 (DVD/, CD/) and PS1 POPS (POPS/*.VCD) games in an OPL/Ouroboros root folder."""
    games = []
    if not root_dir or not os.path.isdir(root_dir):
        return games

    art_dir = os.path.join(root_dir, "ART")
    cfg_dir = os.path.join(root_dir, "CFG")

    # 1. PlayStation 2 games (DVD/, CD/)
    for sub in ("DVD", "CD"):
        sub_path = os.path.join(root_dir, sub)
        if not os.path.isdir(sub_path):
            continue
        for fn in sorted(os.listdir(sub_path)):
            ext = os.path.splitext(fn)[1].lower()
            if ext not in (".iso", ".zso"):
                continue
            full_path = os.path.join(sub_path, fn)
            if not os.path.isfile(full_path):
                continue

            st = os.stat(full_path)
            size_bytes = st.st_size
            fname_id, title = clean_title_from_filename(fn)
            game_id = fname_id or _cached_extract_game_id(full_path, size_bytes, st.st_mtime_ns, is_vcd=False)
            if not game_id:
                game_id = re.sub(r"[^A-Z0-9]+", "_", title.upper())[:14]

            art_map = find_existing_art(art_dir, game_id)
            cfg_exists = os.path.isfile(os.path.join(cfg_dir, f"{game_id}.cfg"))

            games.append({
                "game_id": game_id,
                "platform": "ps2",
                "title": title,
                "filename": fn,
                "rel_path": f"{sub}/{fn}",
                "full_path": full_path,
                "media": sub,
                "format": ext.lstrip(".").upper(),
                "size_mb": round(size_bytes / (1024 * 1024), 1),
                "has_id_prefix": bool(fname_id),
                "art": art_map,
                "has_cfg": cfg_exists,
            })

    # 2. PlayStation 1 games (POPS/*.VCD — Ouroboros Loader POPS support)
    pops_path = os.path.join(root_dir, "POPS")
    if os.path.isdir(pops_path):
        pops_cfg_ids = _read_pops_ids_cfg(pops_path)
        for fn in sorted(os.listdir(pops_path)):
            ext = os.path.splitext(fn)[1].lower()
            if ext != ".vcd":
                continue
            full_path = os.path.join(pops_path, fn)
            if not os.path.isfile(full_path):
                continue

            st = os.stat(full_path)
            size_bytes = st.st_size
            stem = os.path.splitext(fn)[0]
            fname_id, title = clean_title_from_filename(fn)
            cached_cfg_id = pops_cfg_ids.get(stem[:31]) or pops_cfg_ids.get(stem) or ""
            game_id = (
                fname_id
                or _cached_extract_game_id(full_path, size_bytes, st.st_mtime_ns, is_vcd=True)
                or cached_cfg_id
            )
            if not game_id:
                game_id = stem

            art_map = find_existing_art(art_dir, game_id)
            cfg_exists = os.path.isfile(os.path.join(cfg_dir, f"{game_id}.cfg"))

            games.append({
                "game_id": game_id,
                "platform": "ps1",
                "title": title,
                "filename": fn,
                "rel_path": f"POPS/{fn}",
                "full_path": full_path,
                "media": "POPS",
                "format": "VCD",
                "size_mb": round(size_bytes / (1024 * 1024), 1),
                "has_id_prefix": bool(fname_id),
                "art": art_map,
                "has_cfg": cfg_exists,
            })

    games.sort(key=lambda g: (0 if g["platform"] == "ps2" else 1, g["title"].lower()))
    return games


def organize_opl_folder(root_dir: str, rename_files: bool = False) -> dict:
    created = []
    for folder in ("DVD", "CD", "POPS", "ART", "CFG", "CHT", "VMC", "APPS", "THM"):
        p = os.path.join(root_dir, folder)
        if not os.path.isdir(p):
            os.makedirs(p, exist_ok=True)
            created.append(folder)

    renamed = []
    pops_ids_to_cache = {}
    games = scan_ps2_folder(root_dir)
    for g in games:
        valid_id = bool(re.match(r"^[A-Z]{4}_[0-9]{3}\.[0-9]{2}$", g["game_id"]))
        if rename_files and not g["has_id_prefix"] and valid_id:
            orig_ext = os.path.splitext(g["filename"])[1]
            ext = ".VCD" if g["platform"] == "ps1" else orig_ext.lower()
            safe_title = re.sub(r'[<>:"/\\|?*]+', "", g["title"]).strip()
            new_name = f"{g['game_id']}.{safe_title}{ext}"
            new_path = os.path.join(os.path.dirname(g["full_path"]), new_name)
            if not os.path.exists(new_path):
                os.rename(g["full_path"], new_path)
                renamed.append({"from": g["filename"], "to": new_name})
        elif (not rename_files) and g["platform"] == "ps1" and not g["has_id_prefix"] and valid_id:
            stem = os.path.splitext(g["filename"])[0]
            pops_ids_to_cache[stem[:31]] = g["game_id"]

    if pops_ids_to_cache:
        _write_pops_ids_cfg(os.path.join(root_dir, "POPS"), pops_ids_to_cache)

    return {"created_folders": created, "renamed": renamed}
