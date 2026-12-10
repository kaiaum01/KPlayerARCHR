#!/usr/bin/env python3
"""Build the KPlayer ARCH R install ZIP from an explicit runtime allowlist; no personal media.

- Always ships the stable `KPlayer.sh` launcher (no spaces in filename, so
  archr-launcher / PortMaster never breaks across updates), with the updated
  `# KPlayer ARCH R v<VERSION>` header and `KPLAYER_VERSION="<VERSION>"` stamped inside.
- Bundles high-resolution vinyl-disc scraper artwork inside `kplayer/scraper/`
  (transparent 1200x1200 Cover, transparent 1600x490 Marquee, 900x1200 Boxart,
  1920x1080 Fanart) without touching or modifying any user `gamelist.xml`.
"""
from pathlib import Path
import argparse
import hashlib
import os
import re
import zipfile

BASE = Path(__file__).resolve().parents[1]
version_header = (BASE / "source/version.h").read_text(encoding="utf-8")
match = re.search(r'^#define KPLAYER_VERSION "(\d+\.\d+\.\d+)"$', version_header, re.M)
if not match:
    raise SystemExit("source/version.h has no valid KPLAYER_VERSION")
VERSION = match.group(1)
requested = (os.environ.get("KPLAYER_VERSION") or VERSION).removeprefix("v")
if requested != VERSION:
    raise SystemExit(f"Tag version {requested} differs from source/version.h ({VERSION})")
if not re.fullmatch(r"\d+\.\d+\.\d+", VERSION):
    raise SystemExit("KPLAYER_VERSION must be X.Y.Z or vX.Y.Z")

FORBIDDEN_ARCHR_LIB_PREFIXES = (
    "libegl",
    "libgles",
    "libgbm",
    "libgl.",
    "libgl_",
    "libwayland",
    "libvulkan",
)

EXECUTABLE_NAMES = {
    "kplayer",
    "iptv_fetch.py",
    "football_fetch.py",
    "weather_fetch.py",
    "news_fetch.py",
    "file_ops.py",
    "bg_audio.py",
    "system_inject.py",
    "system_tools.py",
    "wifi_transfer.py",
    "tuya_ctl.py",
    "pdf_ops.py",
    "7zzs",
    "updater.py",
    "golazo",
}

DISTRO_USER_IPTV_STUB = '''#!/usr/bin/env python3
"""Minimal Distro-Edition IPTV helper: supports local user playlists only (iptv_usuario/).

Third-party IPTV/VOD/+18 catalogs are intentionally excluded in KPlayer Distro Edition.
"""
from pathlib import Path
from urllib.parse import urlparse
import sys

BASE = Path(__file__).resolve().parent
USER_DIR = BASE / "iptv_usuario"
USER_ADDED = USER_DIR / "Links-Adicionados.m3u"


def _valid_stream_url(url: str) -> bool:
    u = (url or "").strip()
    if not u or any(ch in u for ch in " \\t\\r\\n"):
        return False
    p = urlparse(u)
    return p.scheme in ("http", "https") and bool(p.netloc)


def _iter_user_m3u(user_dir: Path):
    if not user_dir.is_dir():
        return []
    out = []
    for p in sorted(user_dir.iterdir(), key=lambda x: x.name.lower()):
        if p.is_file() and p.suffix.lower() in (".m3u", ".m3u8"):
            out.append(p)
    return out


def _read_m3u(path: Path):
    items = []
    name, logo, group = "", "", ""
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return items
    for raw in text.splitlines():
        line = raw.lstrip("\\ufeff").strip()
        if not line:
            continue
        if line.upper().startswith("#EXTINF:"):
            comma = line.find(",")
            name = line[comma + 1 :].strip() if comma >= 0 else ""
            logo, group = "", ""
            for key in ("tvg-logo", "group-title"):
                token = f'{key}="'
                idx = line.lower().find(token)
                if idx >= 0:
                    start = idx + len(token)
                    end = line.find('"', start)
                    if end > start:
                        if key == "tvg-logo":
                            logo = line[start:end]
                        else:
                            group = line[start:end]
        elif not line.startswith("#"):
            if _valid_stream_url(line):
                items.append((name or f"Canal {len(items) + 1}", line, logo, group))
            name, logo, group = "", "", ""
    return items


def cmd_categories(source: str, out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if source != "usuario":
        out_path.write_text("", encoding="utf-8")
        return 0
    groups = {}
    total = 0
    for f in _iter_user_m3u(USER_DIR):
        for _n, _u, _l, grp in _read_m3u(f):
            total += 1
            key = grp or "Minha Lista"
            groups[key] = groups.get(key, 0) + 1
    lines = [f"all\\tTodos os canais\\t{total}"]
    for k, c in sorted(groups.items(), key=lambda kv: kv[0].lower()):
        lines.append(f"grp:{k}\\t{k}\\t{c}")
    out_path.write_text("\\n".join(lines) + "\\n", encoding="utf-8")
    return 0


def cmd_list(source: str, category: str, out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if source != "usuario":
        out_path.write_text("#EXTM3U\\n", encoding="utf-8")
        return 0
    lines = ["#EXTM3U"]
    target_grp = category[4:] if category.startswith("grp:") else None
    for f in _iter_user_m3u(USER_DIR):
        for n, u, l, grp in _read_m3u(f):
            eff_group = grp or "Minha Lista"
            if category in ("", "all", "__all__") or (target_grp is not None and eff_group == target_grp) or eff_group == category:
                lines.append(f'#EXTINF:-1 tvg-logo="{l}" group-title="{eff_group}",{n}')
                lines.append(u)
    out_path.write_text("\\n".join(lines) + "\\n", encoding="utf-8")
    return 0


def cmd_user_add_url(url: str, name: str = ""):
    if not _valid_stream_url(url):
        print("URL inválida", file=sys.stderr)
        return 2
    USER_DIR.mkdir(parents=True, exist_ok=True)
    if not USER_ADDED.exists():
        USER_ADDED.write_text("#EXTM3U\\n", encoding="utf-8")
    clean_name = (name or "").strip() or urlparse(url).netloc or "Minha IPTV"
    existing = USER_ADDED.read_text(encoding="utf-8", errors="ignore")
    with USER_ADDED.open("a", encoding="utf-8") as fh:
        if existing and not existing.endswith("\\n"):
            fh.write("\\n")
        fh.write(f'#EXTINF:-1 group-title="Adicionados",{clean_name}\\n{url.strip()}\\n')
    return 0


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        return 1
    cmd = args[0]
    if cmd == "categories" and len(args) >= 3:
        return cmd_categories(args[1], Path(args[2]))
    if cmd == "list" and len(args) >= 4:
        return cmd_list(args[1], args[2], Path(args[3]))
    if cmd == "user-add-url" and len(args) >= 2:
        return cmd_user_add_url(args[1], args[2] if len(args) > 2 else "")
    if cmd == "epg" and len(args) >= 4:
        Path(args[3]).parent.mkdir(parents=True, exist_ok=True)
        Path(args[3]).write_text("", encoding="utf-8")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
'''


def stamp_launcher_text(raw: str, ver: str) -> bytes:
    out = re.sub(
        r"^#\s*K\s*PLAYER(?:\s+ARCH\s+R)?(?:\s+v?\d+\.\d+\.\d+)?\b.*$",
        f"# KPlayer ARCH R v{ver} - Arch R / Wayland / PipeWire / PortMaster",
        raw,
        count=1,
        flags=re.MULTILINE | re.IGNORECASE,
    )
    if re.search(r'^KPLAYER_VERSION="[^"]*"', out, flags=re.MULTILINE):
        out = re.sub(
            r'^KPLAYER_VERSION="[^"]*"',
            f'KPLAYER_VERSION="{ver}"',
            out,
            count=1,
            flags=re.MULTILINE,
        )
    return out.encode("utf-8")


def build_release_zip(distro: bool = False, packaged: bool = False, out_path: Path | None = None) -> Path:
    release = BASE / "releases"
    release.mkdir(exist_ok=True)
    default_name = f"KPlayer-v{VERSION}-ArchR-Distro.zip" if distro else f"KPlayer-v{VERSION}-ArchR.zip"
    archive = Path(out_path) if out_path else (release / default_name)
    archive.parent.mkdir(parents=True, exist_ok=True)
    runtime = BASE / "ports" / "kplayer"

    launcher_src = BASE / "ports" / "KPlayer.sh"
    if not launcher_src.is_file():
        raise SystemExit(f"Missing launcher script: {launcher_src}")

    files = [
        BASE / "ports" / "images" / "KPlayer-image.png",
        runtime / "kplayer",
        runtime / "libkp_overlay.so",
        runtime / "kplayer.gptk",
        runtime / "cover.png",
        runtime / "scraper" / "kplayer-image.png",
        runtime / "scraper" / "kplayer-thumb.png",
        runtime / "scraper" / "kplayer-marquee.png",
        runtime / "scraper" / "kplayer-fanart.png",
        runtime / "football_fetch.py",
        runtime / "weather_fetch.py",
        runtime / "news_fetch.py",
        runtime / "news.cfg.example",
        runtime / "file_ops.py",
        runtime / "bg_audio.py",
        runtime / "system_inject.py",
        runtime / "system_tools.py",
        runtime / "wifi_transfer.py",
        runtime / "tuya_ctl.py",
        runtime / "pdf_ops.py",
        runtime / "7zzs",
        runtime / "updater.py",
        runtime / "golazo",
        runtime / "fonts" / "Interface.ttf",
        runtime / "fonts" / "Bold.ttf",
        runtime / "sprites" / "botoes.png",
        runtime / "sprites" / "categorias.png",
        runtime / "sprites" / "controles.png",
        runtime / "sprites" / "README.txt",
        runtime / "lib" / "libvlc.so.5",
        runtime / "lib" / "libvlccore.so.9",
        runtime / "midias" / "README.txt",
        runtime / "iptv" / "README.txt",
        runtime / "iptv_usuario" / "README.txt",
        runtime / "radios_usuario" / "README.txt",
        runtime / "radios_usuario" / "Radio_Ilha_107_1.pls",
        runtime / "radios_usuario" / "Radio Massa.pls",
        runtime / "radios_usuario" / "Aline FM.pls",
        runtime / "radios_usuario" / "Web Radio Capital da Amizade.pls",
        runtime / "radios_usuario" / "Amizade FM.pls",
        runtime / "radios_usuario" / "Abdala FM.pls",
        runtime / "radios_usuario" / "Ilustrada FM 102.3.pls",
    ]
    if not distro:
        files.append(runtime / "iptv_fetch.py")
    files += sorted((runtime / "licencas").glob("*.txt"))

    vlc_plugins_dir = runtime / "lib" / "vlc" / "plugins"
    if vlc_plugins_dir.is_dir():
        for p in sorted(vlc_plugins_dir.rglob("*.so")):
            if not p.is_file():
                continue
            low = p.name.lower()
            if any(low.startswith(pref) for pref in FORBIDDEN_ARCHR_LIB_PREFIXES):
                continue
            files.append(p)

    vlc_share_dir = runtime / "share" / "vlc"
    if vlc_share_dir.is_dir():
        for p in sorted(vlc_share_dir.rglob("*")):
            if p.is_file():
                files.append(p)

    if (runtime / "update-repo.txt").is_file() and not distro:
        files.append(runtime / "update-repo.txt")

    for path in files:
        if not path.is_file():
            raise SystemExit(f"Missing runtime file: {path}")

    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as out:
        # Always write fixed `KPlayer.sh` (version stamped inside) so archr-launcher never loses the port
        launcher_arcname = "KPlayer.sh"
        launcher_bytes = stamp_launcher_text(launcher_src.read_text(encoding="utf-8"), VERSION)
        linfo = zipfile.ZipInfo(launcher_arcname)
        linfo.compress_type = zipfile.ZIP_DEFLATED
        linfo.external_attr = (0o100000 | 0o755) << 16
        out.writestr(linfo, launcher_bytes)

        # Also keep an internal template inside kplayer/ so updater.py can always refresh KPlayer.sh
        tinfo = zipfile.ZipInfo("kplayer/KPlayer.sh.tmpl")
        tinfo.compress_type = zipfile.ZIP_DEFLATED
        tinfo.external_attr = (0o100000 | 0o644) << 16
        out.writestr(tinfo, launcher_bytes)

        for path in files:
            arcname = path.relative_to(BASE / "ports").as_posix()
            info = zipfile.ZipInfo(arcname)
            info.compress_type = zipfile.ZIP_DEFLATED
            mode = 0o755 if path.name in EXECUTABLE_NAMES else 0o644
            info.external_attr = (0o100000 | mode) << 16
            out.writestr(info, path.read_bytes())

        if distro:
            dinfo = zipfile.ZipInfo("kplayer/iptv_fetch.py")
            dinfo.compress_type = zipfile.ZIP_DEFLATED
            dinfo.external_attr = (0o100000 | 0o755) << 16
            out.writestr(dinfo, DISTRO_USER_IPTV_STUB.encode("utf-8"))

            for marker, body in (
                ("kplayer/distro-edition", "1\n"),
                ("kplayer/packaged", "system\n"),
            ):
                minfo = zipfile.ZipInfo(marker)
                minfo.compress_type = zipfile.ZIP_DEFLATED
                minfo.external_attr = (0o100000 | 0o644) << 16
                out.writestr(minfo, body.encode("utf-8"))
        elif packaged:
            minfo = zipfile.ZipInfo("kplayer/packaged")
            minfo.compress_type = zipfile.ZIP_DEFLATED
            minfo.external_attr = (0o100000 | 0o644) << 16
            out.writestr(minfo, b"system\n")

        out.write(BASE / "docs" / "INSTALL.md", "README_INSTALL.md")
        out.write(BASE / "TERMS.md", "TERMS.md")
        out.write(BASE / "LICENSE", "LICENSE")
        for vname in ("kplayer/installed-version.txt", "kplayer/app-version.txt"):
            vinfo = zipfile.ZipInfo(vname)
            vinfo.compress_type = zipfile.ZIP_DEFLATED
            vinfo.external_attr = (0o100000 | 0o644) << 16
            out.writestr(vinfo, (VERSION + "\n").encode("utf-8"))
        notes_file = BASE / "releases" / "RELEASE_NOTES.md"
        changelog_lines = []
        if notes_file.is_file():
            for raw in notes_file.read_text(encoding="utf-8", errors="ignore").splitlines():
                s = raw.strip()
                if s.startswith("- "):
                    cleaned = re.sub(r"\*\*(.+?)\*\*", r"\1", s[2:].strip())
                    cleaned = cleaned.replace("`", "")
                    if cleaned:
                        changelog_lines.append(cleaned)
        if not changelog_lines:
            changelog_lines = [
                f"K PLAYER ARCH R v{VERSION} instalado com sucesso.",
                "Todas as suas configurações, favoritos e mídias foram preservados.",
            ]
        cinfo = zipfile.ZipInfo("kplayer/changelog.txt")
        cinfo.compress_type = zipfile.ZIP_DEFLATED
        cinfo.external_attr = (0o100000 | 0o644) << 16
        out.writestr(cinfo, ("\n".join(changelog_lines[:8]) + "\n").encode("utf-8"))
        out.writestr(
            "SOURCE.txt",
            (
                f"KPlayer ARCH R v{VERSION} — corresponding source\n"
                "The source is distributed in this release's repository/tag.\n"
                "Download the repository source archive for the same tag.\n"
                "It includes source/, tests/, upstream/vlc-3.0.23.tar.xz,\n"
                "patches/kplayer-vlc.patch, build.sh and all component notices.\n"
                "Original interface code: GPL-2.0-or-later. See LICENSE and kplayer/licencas/.\n"
            ).encode("utf-8"),
        )

    with zipfile.ZipFile(archive) as check:
        if check.testzip() is not None:
            raise SystemExit("Install ZIP integrity check failed")

    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix(archive.suffix + ".sha256").write_text(
        f"{checksum}  {archive.name}\n", encoding="utf-8"
    )
    print(f"Created {archive.name}: {archive.stat().st_size} bytes (sha256: {checksum[:16]}...)")
    return archive


def main(argv=None):
    parser = argparse.ArgumentParser(description="Package KPlayer release archive.")
    parser.add_argument("--distro", action="store_true", help="Build Arch R / Distro edition (user IPTV only, updater disabled)")
    parser.add_argument("--packaged", action="store_true", help="Include kplayer/packaged marker to disable internal updater")
    parser.add_argument("--out", type=Path, default=None, help="Output ZIP file path")
    ns = parser.parse_args(argv)
    build_release_zip(distro=ns.distro, packaged=ns.packaged, out_path=ns.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
