<p align="center">
  <img src="docs/images/banner.svg" alt="KPlayer ARCH R v0.0.1 — Portable Media Center for Arch R" width="100%" />
</p>

<h1 align="center">KPlayer ARCH R v0.0.1</h1>

<p align="center">
  <strong>Native Portable Media Center for Arch R (Arch Linux ARM / Wayland / PortMaster — C + SDL2 + libVLC ARM64)</strong><br />
  Music &amp; Videos (.LRC) · File Manager + PDF (PdfCraft) + Editor + .sh + 7-Zip · In-Port Mini-Player (L3+R3) · 10 Visualizers · 18 Themes · Radio · User IPTV · News · Weather · Smart Home · Placar
</p>

<p align="center">
  <a href="README.pt-BR.md">Português (BR)</a> ·
  <a href="docs/INSTALL.md">Installation (Arch R)</a> ·
  <a href="docs/CONTROLS.md">Controls</a> ·
  <a href="docs/MEDIA.md">Media &amp; Lyrics</a> ·
  <a href="docs/BUILD.md">Build Guide</a> ·
  <a href="TERMS.md">Terms &amp; Transparency</a> ·
  <a href="CHANGELOG.md">Changelog</a> ·
  <a href="releases/RELEASE_NOTES.md">v0.0.1 Release Notes</a> ·
  <a href="THIRD_PARTY.md">Licenses</a>
</p>

---

## What's New in KPlayer ARCH R v0.0.1

- **Native Arch Linux ARM (`aarch64`) & Wayland (`sway`) Integration:**
  - Uses `SDL_VIDEODRIVER=wayland` automatically when `WAYLAND_DISPLAY` is active (never forcing `kmsdrm`), dynamic resolution scaling (`640×480`, `720×720`, `1024×768`), PipeWire/PulseAudio/`amem`/ALSA audio routing, and PortMaster discovery at `/storage/roms/ports/PortMaster` (`mod_ArchR.txt`).
- **Self-Contained libVLC & Zero Host Modification:**
  - Bundles plugins inside `$GAMEDIR/lib/vlc/plugins` (`VLC_PLUGIN_PATH`, with `/usr/lib/vlc/plugins` fallback) and never writes to `/etc` or `/usr`.
  - Automatically activates the **Oceano Profundo** theme on first launch while preserving user choice afterward.
- **Arch R Media Paths + Built-In Distro Edition Option:**
  - Reads `/roms/music` and `/roms/mplayer` alongside `/roms(2)/bgmusic`, `/roms(2)/videos`, and `/storage/roms/*`.
  - Supports `-DKPLAYER_DISTRO_EDITION` / `python3 tools/package_release.py --distro` to build `KPlayer-v0.0.1-ArchR-Distro.zip` and `KPLAYER_DISABLE_UPDATER=1` or `kplayer/packaged` for system-packaged updates. IPTV works strictly with user-provided links and playlists (`iptv_usuario/` or on-screen keyboard).
- **In-Port Mini-Player (`L3 + R3`) Without System Injection:**
  - Launch any `.sh` or executable via **Files (`Arquivos`)** with `./kplayer --bg-audio` + `libkp_overlay.so` (`L3 + R3`) or cleanly without it (`KPLAYER_DISABLE_OVERLAY=1`). Toggle automatic prompt/in-port mode under **`SELECT → Opções → Mini-Player nos ports (L3+R3)`**.
- **Full KPlayer Feature Set Preserved:**
  - **6 Languages** (PT-BR, EN, ES, RU, FR, DE) with regional adaptation, **18 Themes**, **10 WMP Visualizers**, **File Manager** (`PdfCraft` PDF reader, Text Editor, official `7zzs` 7-Zip), **Online Radio**, **User IPTV Links & Playlists**, **News & Placar da Bola**, **Open-Meteo Weather (`X`)**, **Smart Home (Smart Life US QR Code)**, **Wi-Fi Transfer**, **Diagnostics & Backups**, and **Auto-Updater (`updates/`)**.

---

## Installation on Arch R (PortMaster / Wayland)

1. Download **`KPlayer-v0.0.1-ArchR.zip`** from **[Releases](../../releases)**. *(Do not install the GitHub source archive.)*
2. Extract it and copy **`KPlayer.sh`** and the **`kplayer/`** directory to `/storage/roms/ports/` (or `/roms/ports/`, `/roms2/ports/`).
3. Add your media to the dedicated folders (fast boot — ROMs/BIOS/saves are never scanned):

| Media Type | SD1 / Storage Path | SD2 Path | Recognized Formats |
| :--- | :--- | :--- | :--- |
| **Music (+ `.lrc`)** | `/roms/music`, `/roms/bgmusic` | `/roms2/music`, `/roms2/bgmusic` | MP3, FLAC, OGG, WAV, M4A, AAC, OPUS |
| **Videos** | `/roms/mplayer`, `/roms/videos` | `/roms2/mplayer`, `/roms2/videos` | MP4, MKV, AVI, MOV, WEBM |
| **User Radio** | `ports/kplayer/radios_usuario/` | — | `.pls`, `.m3u`, `.m3u8`, `.asx` |
| **User IPTV** | `ports/kplayer/iptv_usuario/` | — | `.m3u`, `.m3u8`, `.txt` (or URL via on-screen keyboard) |

4. Launch **Ports → KPlayer** from `archr-launcher`.
5. For portable installations, update directly inside the app via **`SELECT → [A] Verificar atualizações`** (disabled automatically when packaged with `kplayer/packaged` or `KPLAYER_DISABLE_UPDATER=1`).

> **Requirements:** ARM64 (`aarch64`) console running Arch R (`sway` / Wayland, `PipeWire`/`ALSA`, SDL2, PortMaster). See [docs/INSTALL.md](docs/INSTALL.md) for full details.

---

## Main Controls

| Button | Action |
| :---: | :--- |
| **D-pad** | Navigate menus, switch tabs, pick language/theme, or seek ±10s |
| **B** | Confirm / Open / Play / Match details |
| **A** | Back / Cancel |
| **X** | Weather on Home · Queue/Folder in Music · Filter in Football/IPTV · Favorite Radio · Toggle Lyrics in Screensaver |
| **Y** | Lyrics in Music · Refresh data · Toggle Clock/Weather in Screensaver · Terms on Welcome |
| **L1 / R1** | Previous / next track, video, radio station, or live Visualizer in Screensaver |
| **START** | Pause / Resume playback |
| **SELECT** | Open / Close contextual Settings |

See [docs/CONTROLS.md](docs/CONTROLS.md) for the complete screen-by-screen control map.

---

## Transparency, Open Sources & Licenses

- **User Freedom & Open Sources:** IPTV includes no built-in catalogs and exclusively plays links/playlists added by the user, while Online Radio queries the open community directory **Radio-Browser**. KPlayer acts strictly as a media player, hosts no media content, and displays a **Transparency Notice** before streaming sections. Read **[TERMS.md](TERMS.md)**.
- **Build & Packaging:** See [docs/BUILD.md](docs/BUILD.md).
- **License:** Original KPlayer code is licensed under **GPL-2.0-or-later** ([LICENSE](LICENSE)). VLC/libVLC, SDL2, stb, and bundled fonts retain their licenses in [THIRD_PARTY.md](THIRD_PARTY.md) and `ports/kplayer/licencas/`.
- Independent project — not affiliated with VideoLAN, PortMaster, Open-Meteo, or SofaScore.
