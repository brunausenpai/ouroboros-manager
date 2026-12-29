import ctypes
import json
import os
import re
import subprocess
import sys

OPL_FOLDERS = ["DVD", "CD", "ART", "CFG", "VMC", "THM", "CHT", "APPS", "POPS"]


def _count_games_quick(root_dir: str) -> dict:
    ps2 = 0
    ps1 = 0
    for sub in ("DVD", "CD"):
        d = os.path.join(root_dir, sub)
        if os.path.isdir(d):
            try:
                for fn in os.listdir(d):
                    if fn.lower().endswith((".iso", ".zso")):
                        ps2 += 1
            except Exception:
                pass
    pops_dir = os.path.join(root_dir, "POPS")
    if os.path.isdir(pops_dir):
        try:
            for fn in os.listdir(pops_dir):
                if fn.lower().endswith(".vcd"):
                    ps1 += 1
        except Exception:
            pass
    return {"ps2": ps2, "ps1": ps1, "total": ps2 + ps1}


def _check_opl_status(root_dir: str) -> dict:
    existing = [f for f in ("DVD", "CD", "POPS", "ART", "CFG") if os.path.isdir(os.path.join(root_dir, f))]
    counts = _count_games_quick(root_dir)
    return {
        "has_opl": len(existing) >= 2 or ("DVD" in existing) or ("POPS" in existing) or ("ART" in existing),
        "opl_folders": existing,
        "game_count": counts["total"],
        "ps2_count": counts["ps2"],
        "ps1_count": counts["ps1"],
    }


def list_windows_drives() -> list:
    drives = []
    if sys.platform != "win32":
        return drives

    # Query rich disk/volume info via PowerShell CIM (detects USB BusType even for USB HDDs!)
    ps = r"""
$vols = Get-Volume | Where-Object { $_.DriveLetter -ne $null }
$out = @()
foreach ($v in $vols) {
    $dl = [string]$v.DriveLetter
    $bus = ""
    $isSys = ($dl -eq "C")
    try {
        $part = Get-Partition -DriveLetter $dl -ErrorAction SilentlyContinue
        if ($part) {
            if ($part.IsBoot -or $part.IsSystem) { $isSys = $true }
            $disk = Get-Disk -Number $part.DiskNumber -ErrorAction SilentlyContinue
            if ($disk) { $bus = [string]$disk.BusType }
        }
    } catch {}
    $out += [PSCustomObject]@{
        letter = $dl
        label = [string]$v.FileSystemLabel
        fs = [string]$v.FileSystem
        drive_type = [string]$v.DriveType
        bus_type = $bus
        size = [int64]$v.Size
        free = [int64]$v.SizeRemaining
        is_system = [bool]$isSys
    }
}
$out | ConvertTo-Json -Compress
"""
    try:
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
            capture_output=True,
            text=True,
            timeout=8,
            startupinfo=si,
        )
        raw = (proc.stdout or "").strip()
        if raw:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                parsed = [parsed]
            for item in parsed:
                dl = str(item.get("letter") or "").upper()
                if not dl:
                    continue
                root = f"{dl}:\\"
                size_b = int(item.get("size") or 0)
                free_b = int(item.get("free") or 0)
                if size_b <= 0:
                    continue
                is_sys = bool(item.get("is_system")) or dl == "C"
                dtype = str(item.get("drive_type") or "")
                bus = str(item.get("bus_type") or "")
                is_usb = (dtype.lower() == "removable") or (bus.upper() == "USB")
                can_format = is_usb and (not is_sys)
                opl = _check_opl_status(root)
                drives.append({
                    "letter": dl,
                    "path": root,
                    "label": (item.get("label") or "").strip() or ("Pendrive USB" if is_usb else "Disco Local"),
                    "fs": (item.get("fs") or "RAW").strip(),
                    "drive_type": dtype,
                    "bus_type": bus,
                    "is_usb": is_usb,
                    "is_system": is_sys,
                    "can_format": can_format,
                    "size_gb": round(size_b / (1024 ** 3), 2),
                    "free_gb": round(free_b / (1024 ** 3), 2),
                    "used_pct": round(100.0 * (size_b - free_b) / max(size_b, 1), 1),
                    "has_opl": opl["has_opl"],
                    "opl_folders": opl["opl_folders"],
                    "game_count": opl["game_count"],
                    "ps2_count": opl["ps2_count"],
                    "ps1_count": opl["ps1_count"],
                })
    except Exception:
        pass

    # Fallback using Win32 API if PowerShell failed
    if not drives:
        mask = ctypes.windll.kernel32.GetLogicalDrives()
        for i in range(26):
            if not (mask & (1 << i)):
                continue
            dl = chr(65 + i)
            root = f"{dl}:\\"
            dt = ctypes.windll.kernel32.GetDriveTypeW(root)
            if dt not in (2, 3):  # 2=Removable, 3=Fixed
                continue
            try:
                free_b = ctypes.c_ulonglong(0)
                total_b = ctypes.c_ulonglong(0)
                ctypes.windll.kernel32.GetDiskFreeSpaceExW(root, None, ctypes.byref(total_b), ctypes.byref(free_b))
                if total_b.value <= 0:
                    continue
                is_usb = (dt == 2)
                is_sys = (dl == "C")
                opl = _check_opl_status(root)
                drives.append({
                    "letter": dl,
                    "path": root,
                    "label": "Pendrive USB" if is_usb else "Disco Local",
                    "fs": "",
                    "drive_type": "Removable" if is_usb else "Fixed",
                    "bus_type": "USB" if is_usb else "",
                    "is_usb": is_usb,
                    "is_system": is_sys,
                    "can_format": is_usb and (not is_sys),
                    "size_gb": round(total_b.value / (1024 ** 3), 2),
                    "free_gb": round(free_b.value / (1024 ** 3), 2),
                    "used_pct": round(100.0 * (total_b.value - free_b.value) / max(total_b.value, 1), 1),
                    "has_opl": opl["has_opl"],
                    "opl_folders": opl["opl_folders"],
                    "game_count": opl["game_count"],
                    "ps2_count": opl["ps2_count"],
                    "ps1_count": opl["ps1_count"],
                })
            except Exception:
                continue

    # Sort: USB/OPL drives first, then other USB, then non-system fixed, then C:
    drives.sort(key=lambda d: (
        0 if (d["is_usb"] and d["has_opl"]) else (1 if d["is_usb"] else (2 if d["has_opl"] else (4 if d["is_system"] else 3))),
        d["letter"],
    ))
    return drives


def create_opl_folders(root_dir: str) -> list:
    created = []
    for folder in OPL_FOLDERS:
        p = os.path.join(root_dir, folder)
        if not os.path.isdir(p):
            os.makedirs(p, exist_ok=True)
            created.append(folder)
    return created


def format_usb_for_ps2(drive_letter: str, filesystem: str = "exFAT", label: str = "OUROBOROS") -> dict:
    dl = re.sub(r"[^A-Za-z]", "", (drive_letter or "")).upper()[:1]
    if not dl or dl == "C":
        raise ValueError("Unidade inválida ou protegida pelo sistema.")

    fs = (filesystem or "exFAT").strip().upper()
    if fs not in ("EXFAT", "FAT32"):
        raise ValueError("Sistema de arquivos inválido. Use exFAT ou FAT32.")
    fs_ps = "exFAT" if fs == "EXFAT" else "FAT32"

    # Re-verify drive is genuinely a removable/USB non-system drive
    drives = list_windows_drives()
    target = next((d for d in drives if d["letter"] == dl), None)
    if not target:
        raise ValueError(f"Unidade {dl}:\\ não encontrada.")
    if not target["can_format"]:
        raise ValueError(f"A unidade {dl}:\\ não é um pendrive/disco USB removível seguro para formatação.")
    if fs == "FAT32" and target["size_gb"] > 32.0:
        raise ValueError(
            "O Windows não permite formatar unidades maiores que 32 GB em FAT32 nativamente. "
            "Escolha exFAT (recomendado para o Ouroboros/OPL moderno, sem limite de 4 GB por jogo!)."
        )

    clean_label = re.sub(r"[^A-Za-z0-9 _-]", "", (label or "OUROBOROS")).strip()[:11] or "OUROBOROS"

    # Try PowerShell Format-Volume first
    ps_cmd = (
        f"Format-Volume -DriveLetter '{dl}' -FileSystem '{fs_ps}' "
        f"-NewFileSystemLabel '{clean_label}' -Force -Confirm:$false | Out-Null"
    )
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
        capture_output=True,
        text=True,
        timeout=120,
        startupinfo=si,
    )

    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()
        # If access denied / elevation needed, retry with Windows UAC prompt
        if "access" in err.lower() or "denied" in err.lower() or "permiss" in err.lower() or "admin" in err.lower() or "acesso" in err.lower():
            elev_cmd = (
                f"$p = Start-Process powershell -Verb RunAs -Wait -PassThru "
                f"-ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-Command',\"{ps_cmd}\"; "
                f"exit $p.ExitCode"
            )
            proc2 = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", elev_cmd],
                capture_output=True,
                text=True,
                timeout=180,
                startupinfo=si,
            )
            if proc2.returncode != 0:
                raise RuntimeError(f"Falha ao formatar {dl}:\\ (verifique se aceitou a permissão de Administrador e se nenhum programa está usando o pendrive).")
        else:
            raise RuntimeError(f"Falha ao formatar {dl}:\\: {err or 'erro desconhecido'}")

    root = f"{dl}:\\"
    created = create_opl_folders(root)
    return {
        "ok": True,
        "path": root,
        "letter": dl,
        "filesystem": fs_ps,
        "label": clean_label,
        "created_folders": created,
    }
