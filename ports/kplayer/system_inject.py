#!/usr/bin/env python3
"""Arch R Mini-Player guard & status helper for KPlayer ARCH R v0.0.1.

Arch R stores system files under read-only/update-managed /etc and /usr and uses
`archr-launcher` (Wayland/Sway + PortMaster) instead of EmulationStation.
Accordingly, KPlayer ARCH R NEVER modifies /etc/ld.so.preload, systemd units,
/etc/asound.conf, or launcher configs. Background music and the L3+R3 Mini-Player
overlay run strictly in-port via `bg_audio.py` (`./kplayer --bg-audio`).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

AUDIO_STATE_NAME = "system-audio.json"
AUDIO_EXTS = {".mp3", ".flac", ".ogg", ".wav", ".m4a", ".aac", ".opus", ".wma"}


def is_archr_system(root: Path | None = None, base_env: dict[str, str] | None = None) -> bool:
    """Detect Arch R natively; defaults to True unless an explicit non-ArchR root/env is inspected."""
    env = os.environ if base_env is None else base_env
    cfw = (env.get("KPLAYER_CFW") or env.get("CFW_NAME") or "").strip().lower()
    if cfw:
        return "archr" in cfw or "arch-r" in cfw or "arch r" in cfw
    if root is not None:
        if (root / "usr" / "bin" / "archr-launcher").exists():
            return True
        osr = root / "etc" / "os-release"
        if osr.is_file():
            try:
                low = osr.read_text(encoding="utf-8", errors="ignore").lower()
                return "arch r" in low or "archr" in low or "arch-r" in low
            except OSError:
                pass
    return True


def _collect_local_tracks(
    gamedir: Path,
    payload: dict[str, Any] | None = None,
    music_dirs: list[Path] | None = None,
) -> list[dict[str, str]]:
    if payload:
        raw_tracks = payload.get("tracks")
        if isinstance(raw_tracks, list) and raw_tracks:
            cleaned: list[dict[str, str]] = []
            for it in raw_tracks:
                if isinstance(it, dict) and str(it.get("uri") or "").strip():
                    cleaned.append(
                        {
                            "title": str(it.get("title") or "Faixa").strip(),
                            "uri": str(it.get("uri") or "").strip(),
                            "kind": str(it.get("kind") or "music").strip(),
                        }
                    )
            if cleaned:
                return cleaned[:1024]

    dirs = list(music_dirs) if music_dirs is not None else [
        Path("/storage/roms/music"),
        Path("/storage/roms/bgmusic"),
        Path("/roms/music"),
        Path("/roms/bgmusic"),
        Path("/roms2/music"),
        Path("/roms2/bgmusic"),
        gamedir / "midias",
    ]
    tracks: list[dict[str, str]] = []
    seen_uris: set[str] = set()
    for d in dirs:
        if not d.is_dir():
            continue
        try:
            for item in sorted(d.rglob("*")):
                if len(tracks) >= 1024:
                    break
                if item.is_file() and item.suffix.lower() in AUDIO_EXTS:
                    uri = str(item.resolve())
                    if uri not in seen_uris:
                        seen_uris.add(uri)
                        tracks.append(
                            {
                                "title": item.stem,
                                "uri": uri,
                                "kind": "music",
                            }
                        )
        except OSError:
            continue
    return tracks


def get_status(
    gamedir: Path,
    root: Path | None = None,
    check_live_procs: bool = False,
) -> dict[str, Any]:
    _ = root
    _ = check_live_procs
    gdir = gamedir.resolve()
    audio_json = gdir / AUDIO_STATE_NAME
    tracks_count = 0
    if audio_json.is_file():
        try:
            data = json.loads(audio_json.read_text(encoding="utf-8", errors="ignore"))
            if isinstance(data.get("tracks"), list):
                tracks_count = len(data["tracks"])
        except Exception:
            tracks_count = 0
    return {
        "installed": False,
        "archr_native": True,
        "preload_active": False,
        "service_installed": False,
        "daemon_running": False,
        "tracks_count": tracks_count,
    }


def install_system_miniplayer(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
    raise RuntimeError("KPlayer ARCH R nao injeta arquivos em /etc ou /usr; use o Mini-Player integrado nos ports (L3 + R3).")


def uninstall_system_miniplayer(
    gamedir: Path,
    **_kwargs: Any,
) -> dict[str, Any]:
    return {
        "ok": True,
        "installed": False,
        "status": get_status(gamedir),
    }


def sync_audio(
    gamedir: Path,
    audio_json_path: Path | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    gdir = gamedir.resolve()
    target = gdir / AUDIO_STATE_NAME
    payload: dict[str, Any] = {}
    src = Path(audio_json_path) if audio_json_path else target
    if src.is_file():
        try:
            loaded = json.loads(src.read_text(encoding="utf-8", errors="ignore"))
            if isinstance(loaded, dict):
                payload = loaded
        except Exception:
            payload = {}
    tracks = _collect_local_tracks(gdir, payload=payload)
    payload["tracks"] = tracks
    payload.setdefault("version", 1)
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "installed": False,
        "tracks_count": len(tracks),
    }


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    gamedir = Path(__file__).resolve().parent
    cmd = args[0] if args else "status"
    if cmd == "status":
        print(json.dumps(get_status(gamedir), ensure_ascii=False))
        return 0
    if cmd == "sync-audio":
        src = Path(args[1]) if len(args) > 1 else None
        print(json.dumps(sync_audio(gamedir, src), ensure_ascii=False))
        return 0
    if cmd == "uninstall":
        print(json.dumps(uninstall_system_miniplayer(gamedir), ensure_ascii=False))
        return 0
    if cmd == "install":
        print("Injecao em /etc e /usr desativada no KPlayer ARCH R; use o Mini-Player integrado nos ports (L3 + R3).", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
