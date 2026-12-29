<p align="center">
  <img src="assets/ouroboros.png" alt="Ouroboros Manager Logo" width="128" />
</p>

<h1 align="center">Ouroboros Manager</h1>

<p align="center">
  <strong>Official Windows companion app built for <a href="https://github.com/brunausenpai/ouroboros-loader">Ouroboros Loader</a> (PlayStation 2 &amp; PlayStation 1 POPS) — HD artwork, PS2-native PDF manuals &amp; USB/OPL setup</strong>
</p>

<p align="center">
  🇺🇸 <strong>English</strong> &nbsp;|&nbsp; 🇧🇷 <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Version-v1.1.0-e02a36?style=flat-square" alt="Version v1.1.0" />
  <img src="https://img.shields.io/badge/Platform-Windows%2010%2F11%20(x64)-0078D6?style=flat-square" alt="Windows" />
  <img src="https://img.shields.io/badge/PlayStation-PS2%20%26%20PS1%20(POPS)-a78bfa?style=flat-square" alt="PS2 & PS1" />
  <img src="https://img.shields.io/badge/Languages-EN%20%7C%20PT--BR-3fcfc0?style=flat-square" alt="Languages" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=flat-square" alt="MIT License" />
</p>

<p align="center">
  <img src="docs/preview-en.gif" alt="Ouroboros Manager Showcase (English)" width="820" />
</p>

---

## Overview

> [!IMPORTANT]
> **Built for [Ouroboros Loader](https://github.com/brunausenpai/ouroboros-loader) (PS2 & PS1):** This application is specifically designed to be used with **[Ouroboros Loader](https://github.com/brunausenpai/ouroboros-loader)** on PlayStation 2 — including its **3D PS2 DVD Keep-Case** and **1:1 Square PS1 CD Jewel Case** covers (`COV`, `COV2`, `LAB`, `ICO`), full-screen backgrounds (`BG`), clear logos (`LGO`), screenshots (`SCR`, `SCR2`), and native PS2 PDF manual reader (`_MANUAL.pdf`). It also remains compatible with standard Open PS2 Loader (OPL) and POPStarter folder layouts.

**Ouroboros Manager** is a modern, simplified desktop companion app for PlayStation 2 & PlayStation 1 (**Ouroboros Loader**) libraries. It automatically scans your PS2 `.iso`/`.zso` games and PS1 `.VCD` (POPS) games, downloads high-quality artwork from **LaunchBox GamesDB**, fetches official PDF game manuals across **3 sources** (with automatic conversion to PS2-native baseline JPEG PDFs), and prepares or formats USB flash drives with the complete folder structure in one click.

<p align="center">
  <img src="docs/screenshots/library-en.png" alt="Ouroboros Manager Library" width="880" />
</p>

---

## What's New in v1.1.0

- **Full PlayStation 1 (POPS / `.VCD`) Support:**
  - Automatically scans `POPS/*.VCD` alongside PS2 `DVD/` and `CD/`, with sidebar platform tabs (**All / PS2 / PS1**) and platform badges.
  - Universal PS1 Game ID detection from POPStarter `.VCD` images (ISO9660 `SYSTEM.CNF` inside raw 2352-byte CD sectors after the 1 MiB header, `0x109300` probe fallback, and `POPS/pops_ids.cfg` cache support).
  - Pre-indexed dual-platform database: **4,788 PS2 + 4,654 PS1 games** (`90,105` LaunchBox artworks) and **3,025 local PDF manuals** (`1,739` PS2 + `1,286` PS1 from VideoGameManual.com).
  - 3-source PS1 manual fallback (**VideoGameManual PS1** → **GamesDatabase.org** → **Archive.org**) with multi-disc tag cleaning (`Disc 1`, `CD 2`) and official alternate-title lookup.
  - Authentic **1:1 Square PS1 CD Jewel Case** artwork proportions (`256×256` PS2 / `512×512` HD for `COV`/`COV2`, `48×256` / `96×512` for `LAB`), tailored for Ouroboros Loader's 3D PS1 Jewel Case.
  - OPL Organizer now creates `POPS/`, supports renaming `.VCD` files with Game ID prefix, and writes `POPS/pops_ids.cfg` for unprefixed VCDs.
- **Performance, Image Quality & UX Improvements:**
  - **Up to 50× faster rescans** with in-memory `(file, size, mtime)` Game ID caching and `ART/` directory `mtime` normalization caching.
  - **Zero-distortion center-crop (`ImageOps.fit`)** for `BG`, `SCR`, and `SCR2` so widescreen images never stretch on 4:3 displays.
  - **Drag & Drop** images (`PNG`/`JPG`/`WEBP`/`BMP`) and `.pdf` manuals directly onto any media card.
  - **Quick library filters** (`All`, `Incomplete`, `No PDF` with live counts) and **keyboard navigation** (`↑`/`↓` to browse games, `Esc` to close modals).
  - **Selective Batch Download** (pick specific media slots and filter by `All`, `PS2 Only`, or `PS1 Only`), direct **`📂 Open ART/`** Explorer shortcut in Tools, and 100% bilingual (EN / PT-BR) modals.

---

## Features

- **USB Drive Detection & PS2 Formatter:** Automatically detects connected USB drives, shows OPL/POPS status and PS2 + PS1 game counts, warns if a USB drive is formatted as NTFS, and lets you safely format removable USB drives to **exFAT** or **FAT32** while creating all OPL/Ouroboros folders (`DVD`, `CD`, `POPS`, `ART`, `CFG`, `VMC`, `THM`, `CHT`, `APPS`). Internal/system drives (like `C:\`) are protected from formatting.
- **Universal PS2 & PS1 Game ID Scanner:** Reads exact Disc IDs (`SLUS`, `SLES`, `SLPM`, `SLPS`, `SCUS`, `SCES`, `SCKA`, `SLKA`, `PAPX`, `PBPX`, etc.) directly from ISO9660 `SYSTEM.CNF` inside PS2 `.iso`/`.zso` and PS1 `.VCD` images.
- **LaunchBox GamesDB Artwork (9 Media Slots · Auto-PNG):**
  - `BG` (Background — center-cropped without distortion, with fallback to *Screenshot - Game Title* and *Screenshot - Gameplay*)
  - `LGO` (Clear Logo)
  - `COV` (Front Box Art — PS2 DVD Keep-Case or 1:1 PS1 Jewel Case)
  - `COV2` (Back Box Art — PS2 DVD Keep-Case or 1:1 PS1 Jewel Case)
  - `LAB` (Spine / Label)
  - `ICO` (Disc Art)
  - `SCR` & `SCR2` (Game Screenshots 1 & 2)
  - `MANUAL` (PS2-compatible PDF Manual)
  - Automatically converts non-PNG artwork in `ART/` to `.png` to prevent conflicts on PS2 hardware.
- **3-Source PDF Manual Engine + PS2 Auto-Conversion (PS2 & PS1):**
  1. **VideoGameManual.com** (`PS2` + `PS1` indexed locally — `3,025` manuals)
  2. **GamesDatabase.org** (automatic fallback for PS2 & PS1)
  3. **Internet Archive (`archive.org`)** (automatic fallback for PS2 & PS1)
  - Uses official LaunchBox alternate titles for the **same game** (with a sequel-number guard so it never pulls a manual from another game in the series).
  - Automatically converts `JPXDecode` (JPEG 2000) and oversized scans into PS2-native `DCTDecode` baseline JPEG PDFs (`768×1080`) for fast, reliable reading on PS2 hardware and PCSX2.
- **Real-Time PS2 & PS1 Autocomplete + Drag & Drop PC Import:** Quickly match any unusual filename against **9,442 PlayStation titles** (`4,788` PS2 + `4,654` PS1) in the local LaunchBox catalog, or drag & drop / pick your own images (`PNG`/`JPG`/`WEBP`/`BMP`) and `.pdf` manuals directly from your PC (`📂 PC`).
- **Built-in CFG Editor & OPL/POPS Folder Organizer:** Edit `CFG/{GAME_ID}.cfg` metadata (`Media=PS1, Format=VCD` for PS1) and organize/rename game files.
- **Bilingual UI (English & Português):** Instant `🇺🇸 EN` / `🇧🇷 PT` toggle across every screen and modal.

<p align="center">
  <img src="docs/screenshots/drives-en.png" alt="Ouroboros Manager USB Drive Picker" width="880" />
</p>

---

## Download & Quick Start (Windows)

### Option 1 — Portable Windows Executable (Recommended)
1. Download `OuroborosManager-v1.1.0-win64.zip` from the [**Releases**](https://github.com/brunausenpai/ouroboros-manager/releases) page.
2. Extract the folder anywhere on your PC (no Python installation required; the LaunchBox PS2+PS1 & VideoGameManual database is pre-indexed inside `data/`).
3. Run `OuroborosManager.exe`.
4. Pick your PS2 USB drive, format a new USB drive for PS2, or select a local/SMB folder containing `DVD/`, `CD/`, or `POPS/`.

### Option 2 — Run from Source (Python 3.10+)
```bash
git clone https://github.com/brunausenpai/ouroboros-manager.git
cd ouroboros-manager
pip install -r requirements.txt
python ouroboros_app.py
```
> On first launch from source, open **⚙ Tools → Update Database** once to index the LaunchBox PS2 + PS1 catalogs and VideoGameManual PDF lists locally into `data/ouroboros_db.sqlite`.

### Build the Native Windows `.exe`
```bash
pyinstaller --noconfirm OuroborosManager.spec
```

---

## OPL / Ouroboros Media Naming Convention

All downloaded and imported files are automatically converted to PNG (or PS2-native PDF), resized (`PS2 Optimized` or `HD 720p`), and saved inside `<ROOT>/ART/`:

| Slot | Filename Pattern | PS2 Format | PS1 (Jewel Case 1:1) Format |
| :--- | :--- | :--- | :--- |
| Background | `{GAME_ID}_BG.png` | PNG (`640×480` / `1280×720`) | PNG (`640×480` / `1280×720`) |
| Clear Logo | `{GAME_ID}_LGO.png` | PNG with transparency | PNG with transparency |
| Front Cover | `{GAME_ID}_COV.png` | PNG (`256×360` / `512×720`) | PNG (`256×256` / `512×512`) |
| Back Cover | `{GAME_ID}_COV2.png` | PNG (`256×360` / `512×720`) | PNG (`256×256` / `512×512`) |
| Spine / Label | `{GAME_ID}_LAB.png` | PNG (`48×360` / `96×720`) | PNG (`48×256` / `96×512`) |
| Disc Art | `{GAME_ID}_ICO.png` | PNG with transparency | PNG with transparency |
| Screenshot 1 | `{GAME_ID}_SCR.png` | PNG (`320×240` / `640×480`) | PNG (`320×240` / `640×480`) |
| Screenshot 2 | `{GAME_ID}_SCR2.png` | PNG (`320×240` / `640×480`) | PNG (`320×240` / `640×480`) |
| PDF Manual | `{GAME_ID}_MANUAL.pdf` | Baseline JPEG (`DCTDecode`) PDF | Baseline JPEG (`DCTDecode`) PDF |

---

## Credits & Acknowledgments

Ouroboros Manager was built using and relies on the following amazing open-source projects and community databases:

- **[LaunchBox Games Database](https://gamesdb.launchbox-app.com/)** — Metadata, alternate game titles, and artwork catalog for PlayStation 2 and PlayStation 1.
- **[VideoGameManual.com](https://www.videogamemanual.com/)** — Primary community archive of scanned [PS2](https://www.videogamemanual.com/PS2/) and [PS1](https://www.videogamemanual.com/ps1/index.html) PDF manuals.
- **[GamesDatabase.org](https://www.gamesdatabase.org/)** — Secondary fallback source for PlayStation 2 and PlayStation 1 manuals.
- **[Internet Archive (archive.org)](https://archive.org/)** — Community preservation archive used as an additional fallback for rare PS2 & PS1 manuals.
- **[Open PS2 Loader (OPL)](https://github.com/ps2homebrew/Open-PS2-Loader)** & **[Ouroboros Loader](https://github.com/brunausenpai/ouroboros-loader)** — PlayStation 2 & PS1 (POPS) loader ecosystem, folder specification, and `ART/` + `CFG/` standards.

> [!NOTE]
> **AI-Assisted Development:** Artificial Intelligence (AI) tools were used to assist in the design, development, documentation, and testing of this project.

---

## License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.
