<p align="center">
  <img src="assets/ouroboros.png" alt="Ouroboros Manager Logo" width="128" />
</p>

<h1 align="center">Ouroboros Manager</h1>

<p align="center">
  <strong>Official Windows companion app built for <a href="https://github.com/brunausenpai/ouroboros-loader">Ouroboros Loader</a> (PlayStation 2) — HD artwork, PS2-native PDF manuals &amp; USB/OPL setup</strong>
</p>

<p align="center">
  🇺🇸 <strong>English</strong> &nbsp;|&nbsp; 🇧🇷 <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Windows%2010%2F11%20(x64)-0078D6?style=flat-square" alt="Windows" />
  <img src="https://img.shields.io/badge/PlayStation%202-OPL%20%2F%20Ouroboros-e02a36?style=flat-square" alt="PS2" />
  <img src="https://img.shields.io/badge/Languages-EN%20%7C%20PT--BR-3fcfc0?style=flat-square" alt="Languages" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=flat-square" alt="MIT License" />
</p>

<p align="center">
  <a href="https://github.com/brunausenpai/ouroboros-manager/releases/download/v1.0.0/Ouroboros_Manager_Showcase_EN.mp4">
    <img src="docs/preview-en.gif" alt="Ouroboros Manager Showcase Video (English)" width="820" />
  </a><br />
  <a href="https://github.com/brunausenpai/ouroboros-manager/releases/download/v1.0.0/Ouroboros_Manager_Showcase_EN.mp4"><strong>▶ Watch Full 1080p Showcase Video with Audio (English · MP4)</strong></a>
  &nbsp;·&nbsp;
  <a href="https://github.com/brunausenpai/ouroboros-manager/releases/download/v1.0.0/Ouroboros_Manager_Showcase_PT.mp4">🇧🇷 Português (MP4)</a>
</p>

---

## Overview

> [!IMPORTANT]
> **Built for [Ouroboros Loader](https://github.com/brunausenpai/ouroboros-loader) (PS2):** This application is specifically designed to be used with **[Ouroboros Loader](https://github.com/brunausenpai/ouroboros-loader)** on PlayStation 2 — including its 3D keep-case cover art (`COV`, `COV2`, `LAB`, `ICO`), full-screen backgrounds (`BG`), clear logos (`LGO`), screenshots (`SCR`, `SCR2`), and native PS2 PDF manual reader (`_MANUAL.pdf`). It also remains compatible with standard Open PS2 Loader (OPL) folder layouts.

**Ouroboros Manager** is a modern, simplified desktop companion app for PlayStation 2 **Ouroboros Loader** libraries. It automatically scans your PS2 `.iso` and `.zso` (LZ4-compressed) games, downloads high-quality artwork from **LaunchBox GamesDB**, fetches official PDF game manuals across **3 sources** (with automatic conversion to PS2-native baseline JPEG PDFs), and prepares or formats USB flash drives with the complete folder structure in one click.

<p align="center">
  <img src="docs/screenshots/library-en.png" alt="Ouroboros Manager Library" width="880" />
</p>

---

## Features

- **USB Drive Detection & PS2 Formatter:** Automatically detects connected USB drives, shows OPL status and game counts, warns if a USB drive is formatted as NTFS, and lets you safely format removable USB drives to **exFAT** or **FAT32** while creating all OPL/Ouroboros folders (`DVD`, `CD`, `ART`, `CFG`, `VMC`, `THM`, `CHT`, `APPS`, `POPS`). Internal/system drives (like `C:\`) are protected from formatting.
- **ISO & ZSO Game ID Scanner:** Reads exact PS2 Game IDs (`SLUS`, `SLES`, `SLPM`, `SLPS`, `SCUS`, `SCES`, etc.) directly from both `.iso` and `.zso` images.
- **LaunchBox GamesDB Artwork (9 Media Slots):**
  - `BG` (Background — with automatic fallback to *Screenshot - Game Title* and *Screenshot - Gameplay* when no fanart exists)
  - `LGO` (Clear Logo)
  - `COV` (Front Box Art)
  - `COV2` (Back Box Art)
  - `LAB` (Spine / Label)
  - `ICO` (Disc Art)
  - `SCR` & `SCR2` (Game Screenshots 1 & 2)
  - `MANUAL` (PS2-compatible PDF Manual)
- **3-Source PDF Manual Engine + PS2 Auto-Conversion:**
  1. **VideoGameManual.com** (indexed locally)
  2. **GamesDatabase.org** (automatic fallback)
  3. **Internet Archive (`archive.org`)** (automatic fallback)
  - Uses official LaunchBox alternate titles for the **same game** (with a sequel-number guard so it never pulls a manual from another game in the series).
  - Automatically converts `JPXDecode` (JPEG 2000) and oversized scans into PS2-native `DCTDecode` baseline JPEG PDFs (`768×1080`) for fast, reliable reading on PS2 hardware and PCSX2.
- **Real-Time PS2 Autocomplete & Local PC Import:** Quickly match any unusual filename against all **4,788 PS2 titles** in the local LaunchBox catalog, or import your own custom images (`PNG`/`JPG`/`WEBP`/`BMP`) and `.pdf` manuals directly from your PC (`📂 PC`).
- **Built-in CFG Editor & OPL Folder Organizer:** Edit `CFG/{GAME_ID}.cfg` metadata and organize/rename game files.
- **Bilingual UI (English & Português):** Instant `🇺🇸 EN` / `🇧🇷 PT` toggle right in the app header.

<p align="center">
  <img src="docs/screenshots/drives-en.png" alt="Ouroboros Manager USB Drive Picker" width="880" />
</p>

---

## Download & Quick Start (Windows)

### Option 1 — Portable Windows Executable (Recommended)
1. Download `OuroborosManager-v1.0.0-win64.zip` from the [**Releases**](https://github.com/brunausenpai/ouroboros-manager/releases) page.
2. Extract the folder anywhere on your PC (no Python installation required; the LaunchBox & VideoGameManual database is pre-indexed inside `data/`).
3. Run `OuroborosManager.exe`.
4. Pick your PS2 USB drive, format a new USB drive for PS2, or select a local/SMB folder containing `DVD/` or `CD/`.

### Option 2 — Run from Source (Python 3.10+)
```bash
git clone https://github.com/brunausenpai/ouroboros-manager.git
cd ouroboros-manager
pip install -r requirements.txt
python ouroboros_app.py
```
> On first launch from source, open **⚙ Tools → Update Database** once to index the LaunchBox PS2 catalog and VideoGameManual PDF list locally into `data/ouroboros_db.sqlite`.

### Build the Native Windows `.exe`
```bash
pyinstaller --noconfirm OuroborosManager.spec
```

---

## OPL / Ouroboros Media Naming Convention

All downloaded and imported files are automatically converted, resized (`PS2 Optimized` or `HD 720p`), and saved inside `<PS2_ROOT>/ART/`:

| Slot | Filename Pattern | Format |
| :--- | :--- | :--- |
| Background | `{GAME_ID}_BG.jpg` | JPEG (`640×480` PS2 / `1280×720` HD) |
| Clear Logo | `{GAME_ID}_LGO.png` | PNG with transparency |
| Front Cover | `{GAME_ID}_COV.png` | PNG |
| Back Cover | `{GAME_ID}_COV2.png` | PNG |
| Spine / Label | `{GAME_ID}_LAB.png` | PNG |
| Disc Art | `{GAME_ID}_ICO.png` | PNG with transparency |
| Screenshot 1 | `{GAME_ID}_SCR.jpg` | JPEG (`320×240` PS2 / `640×480` HD) |
| Screenshot 2 | `{GAME_ID}_SCR2.jpg` | JPEG (`320×240` PS2 / `640×480` HD) |
| PDF Manual | `{GAME_ID}_MANUAL.pdf` | Baseline JPEG (`DCTDecode`) PDF |

---

## Credits & Acknowledgments

Ouroboros Manager was built using and relies on the following amazing open-source projects and community databases:

- **[LaunchBox Games Database](https://gamesdb.launchbox-app.com/)** — Metadata, alternate game titles, and artwork catalog for PlayStation 2.
- **[VideoGameManual.com](https://www.videogamemanual.com/PS2/)** — Primary community archive of scanned PlayStation 2 PDF manuals.
- **[GamesDatabase.org](https://www.gamesdatabase.org/)** — Secondary fallback source for PlayStation 2 manuals.
- **[Internet Archive (archive.org)](https://archive.org/)** — Community preservation archive used as an additional fallback for rare PS2 manuals.
- **[Open PS2 Loader (OPL)](https://github.com/ps2homebrew/Open-PS2-Loader)** & **[Ouroboros Loader](https://github.com/brunausenpai/ouroboros-loader)** — PlayStation 2 game loader ecosystem, folder specification, and `ART/` + `CFG/` standards.

> [!NOTE]
> **AI-Assisted Development:** Artificial Intelligence (AI) tools were used to assist in the design, development, documentation, and testing of this project.

---

## License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.
