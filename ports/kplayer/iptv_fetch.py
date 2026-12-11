#!/usr/bin/env python3
"""User-only IPTV link & local playlist manager for KPlayer Arch R.

Supports exclusively user-provided playlists and stream links:
  - Local .m3u / .m3u8 / .txt files in ports/kplayer/iptv_usuario/ (and non-hidden files in iptv/)
  - User-added stream or playlist URLs in ports/kplayer/iptv_usuario/playlists.txt

CLI subcommands:
  iptv_fetch.py categories usuario <out_tsv> [--refresh]
  iptv_fetch.py list usuario <cat_id> <out_m3u8> [--refresh]
  iptv_fetch.py user-add-url <url> [name]
  iptv_fetch.py user-del-url <url>
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import hashlib
import ipaddress
import os
import re
import sys
import time
import urllib.parse
import urllib.request

try:
    import iptv_catalog as optional_catalog
except ModuleNotFoundError as exc:
    if exc.name != "iptv_catalog":
        raise
    optional_catalog = None

UA = "KPlayer-ArchR/0.0.2"
CACHE_DIR = Path("iptv/.cache")
USER_DIR = Path("iptv_usuario")
USER_PLAYLISTS_FILE = USER_DIR / "playlists.txt"
ATTR_RE = re.compile(r'([a-zA-Z0-9_-]+)="([^"]*)"')
DIRECT_MEDIA_EXTS = (
    ".mp4", ".mkv", ".avi", ".webm", ".flv", ".mov", ".ts", ".m4v", ".mp3", ".aac", ".ogg",
)


def is_safe_url(raw: str) -> bool:
    try:
        parsed = urllib.parse.urlparse(raw.strip())
    except Exception:
        return False
    if parsed.scheme not in ("http", "https"):
        return False
    host = (parsed.hostname or "").lower()
    if not host or host in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
        return False
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return False
    except ValueError:
        pass
    return True


def sanitize_attr(val: str) -> str:
    return val.replace('"', "'").replace("\r", " ").replace("\n", " ").replace("\t", " ").strip()


def sanitize_title(val: str) -> str:
    return val.replace("\r", " ").replace("\n", " ").replace("\t", " ").strip()


def write_atomic(out_path: Path, text: str) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, out_path)


def fetch_text_cached(
    url: str,
    cache_key: str,
    ttl_seconds: int = 900,
    refresh: bool = False,
    timeout: int = 16,
    max_bytes: int = 16 * 1024 * 1024,
) -> str:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    safe_key = re.sub(r"[^a-zA-Z0-9._-]", "_", cache_key)
    cache_path = CACHE_DIR / safe_key
    if not refresh and cache_path.is_file():
        try:
            age = time.time() - cache_path.stat().st_mtime
            if age < ttl_seconds and cache_path.stat().st_size > 0:
                return cache_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            pass
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ctype = (resp.headers.get("Content-Type") or "").lower()
            if ctype.startswith(("video/", "audio/")):
                return ""
            data = resp.read(max_bytes)
        text = data.decode("utf-8", errors="replace")
        tmp = cache_path.with_suffix(".tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, cache_path)
        return text
    except Exception:
        if cache_path.is_file():
            return cache_path.read_text(encoding="utf-8", errors="replace")
        raise


def is_hls_media_manifest(text: str) -> bool:
    upper = text[:4096].upper()
    return (
        "#EXT-X-TARGETDURATION" in upper
        or "#EXT-X-STREAM-INF" in upper
        or "#EXT-X-MEDIA-SEQUENCE" in upper
    )


def parse_m3u_entries(text: str, default_group: str = "Minha Lista") -> list[dict[str, str]]:
    if is_hls_media_manifest(text):
        return []
    entries: list[dict[str, str]] = []
    name = ""
    logo = ""
    group = ""
    tvg_id = ""
    for raw in text.splitlines():
        line = raw.lstrip("\ufeff").strip()
        if not line:
            continue
        if line.upper().startswith("#EXTINF:"):
            comma = line.find(",")
            name = line[comma + 1 :].strip() if comma >= 0 else ""
            attrs = {k.lower(): v for k, v in ATTR_RE.findall(line)}
            logo = attrs.get("tvg-logo", "")
            group = attrs.get("group-title", "")
            tvg_id = attrs.get("tvg-id", "")
        elif not line.startswith("#"):
            if (line.startswith("http://") or line.startswith("https://")) and " " not in line and "\t" not in line:
                entries.append(
                    {
                        "name": name or f"Canal {len(entries) + 1}",
                        "url": line,
                        "logo": logo,
                        "group": group or default_group,
                        "id": tvg_id,
                    }
                )
            name = logo = group = tvg_id = ""
    return entries


def format_m3u_entries(entries: list[dict[str, str]]) -> str:
    lines = ["#EXTM3U"]
    for item in entries:
        lines.append(
            f'#EXTINF:-1 tvg-id="{sanitize_attr(item.get("id", ""))}" '
            f'tvg-logo="{sanitize_attr(item.get("logo", ""))}" '
            f'group-title="{sanitize_attr(item.get("group", ""))}",'
            f'{sanitize_title(item.get("name", "Item"))}'
        )
        lines.append(item["url"])
    return "\n".join(lines) + "\n"


def load_user_playlists_meta() -> list[tuple[str, str]]:
    USER_DIR.mkdir(parents=True, exist_ok=True)
    if not USER_PLAYLISTS_FILE.is_file():
        return []
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    for raw in USER_PLAYLISTS_FILE.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "\t" in line:
            label, url = line.split("\t", 1)
            label, url = label.strip(), url.strip()
        else:
            url = line
            parsed = urllib.parse.urlparse(url)
            label = parsed.hostname or "Lista URL"
        if is_safe_url(url) and url not in seen:
            seen.add(url)
            out.append((label or "Lista URL", url))
    return out


def _looks_like_direct_media_url(url: str) -> bool:
    path_low = (urllib.parse.urlparse(url).path or "").lower()
    return path_low.endswith(DIRECT_MEDIA_EXTS)


def load_user_entries(refresh: bool = False) -> list[dict[str, str]]:
    USER_DIR.mkdir(parents=True, exist_ok=True)
    entries: list[dict[str, str]] = []
    seen_urls: set[str] = set()

    for directory in (USER_DIR, Path("iptv")):
        if not directory.is_dir():
            continue
        for path in sorted(directory.iterdir()):
            if not path.is_file() or path.name.startswith("."):
                continue
            low = path.name.lower()
            if low in ("readme.txt", "playlists.txt") or not low.endswith((".m3u", ".m3u8", ".txt")):
                continue
            try:
                content = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            default_grp = path.stem.replace("_", " ").strip() or "Minha Lista"
            for item in parse_m3u_entries(content, default_group=default_grp):
                if item["url"] not in seen_urls:
                    seen_urls.add(item["url"])
                    entries.append(item)

    urls = load_user_playlists_meta()
    catalog_importer = None if Path(__file__).with_name("distro-edition").is_file() else optional_catalog
    if urls:
        def _load_one(label: str, url: str) -> list[dict[str, str]]:
            direct_item = [{
                "name": label or "Link IPTV",
                "url": url,
                "logo": "",
                "group": "Links adicionados",
                "id": "Link direto",
            }]
            if _looks_like_direct_media_url(url):
                return direct_item
            key = "user_" + hashlib.sha1(url.encode("utf-8")).hexdigest()[:16] + ".m3u"
            try:
                content = fetch_text_cached(url, key, ttl_seconds=900, refresh=refresh, timeout=18)
                if is_hls_media_manifest(content):
                    return [{
                        "name": label or "Stream HLS",
                        "url": url,
                        "logo": "",
                        "group": "Links adicionados",
                        "id": "Stream HLS",
                    }]
                parsed = parse_m3u_entries(content, default_group=label)
                if parsed:
                    return parsed
                if catalog_importer is not None:
                    catalog = catalog_importer.load_catalog(
                        url, content, fetch_text_cached, is_safe_url, refresh)
                    if catalog is not None:
                        return catalog
                return direct_item
            except Exception:
                return direct_item

        with ThreadPoolExecutor(max_workers=4) as ex:
            futs = [ex.submit(_load_one, label, url) for label, url in urls]
            for fut in as_completed(futs):
                for item in fut.result():
                    if item["url"] not in seen_urls:
                        seen_urls.add(item["url"])
                        entries.append(item)

    return entries


def cmd_categories(source: str, out_path: Path, refresh: bool = False) -> bool:
    if source != "usuario":
        write_atomic(out_path, "")
        return False
    entries = load_user_entries(refresh)
    counts: dict[str, int] = {}
    for item in entries:
        g = item["group"] or "Minha Lista"
        counts[g] = counts.get(g, 0) + 1
    rows: list[tuple[str, str, int]] = [("all", "Todos os canais", len(entries))]
    for grp in sorted(counts.keys(), key=lambda s: s.lower()):
        rows.append((f"grp:{grp}", grp, counts[grp]))
    lines = [f"{sanitize_title(cid)}\t{sanitize_title(cname)}\t{cnt}" for cid, cname, cnt in rows]
    write_atomic(out_path, "\n".join(lines) + ("\n" if lines else ""))
    return True


def cmd_list(source: str, cat_id: str, out_path: Path, refresh: bool = False) -> bool:
    if source != "usuario":
        write_atomic(out_path, "#EXTM3U\n")
        return False
    entries = load_user_entries(refresh)
    if cat_id.startswith("grp:"):
        target = cat_id[4:]
        entries = [e for e in entries if (e["group"] or "Minha Lista") == target]
    write_atomic(out_path, format_m3u_entries(entries))
    return True


def cmd_user_add_url(url: str, name: str = "") -> bool:
    url = url.strip()
    if not is_safe_url(url):
        sys.stderr.write("Invalid or unsafe URL\n")
        return False
    USER_DIR.mkdir(parents=True, exist_ok=True)
    existing = load_user_playlists_meta()
    for _, existing_url in existing:
        if existing_url == url:
            return True
    parsed = urllib.parse.urlparse(url)
    label = sanitize_title(name) if name else (parsed.hostname or "Lista IPTV")
    existing.append((label, url))
    lines = [f"{lbl}\t{u}" for lbl, u in existing]
    write_atomic(USER_PLAYLISTS_FILE, "\n".join(lines) + "\n")
    return True


def cmd_user_del_url(url: str) -> bool:
    url = url.strip()
    existing = load_user_playlists_meta()
    filtered = [(lbl, u) for lbl, u in existing if u != url]
    lines = [f"{lbl}\t{u}" for lbl, u in filtered]
    write_atomic(USER_PLAYLISTS_FILE, ("\n".join(lines) + "\n") if lines else "")
    return True


def main() -> int:
    raw_argv = sys.argv[1:]
    refresh = "--refresh" in raw_argv
    args: list[str] = []
    idx = 0
    while idx < len(raw_argv):
        tok = raw_argv[idx]
        if tok == "--refresh":
            idx += 1
            continue
        if tok == "--lang" and idx + 1 < len(raw_argv):
            idx += 2
            continue
        if tok.startswith("--lang="):
            idx += 1
            continue
        args.append(tok)
        idx += 1
    if not args:
        sys.stderr.write(
            "Usage:\n"
            "  iptv_fetch.py categories usuario <out_tsv> [--refresh]\n"
            "  iptv_fetch.py list usuario <cat_id> <out_m3u8> [--refresh]\n"
            "  iptv_fetch.py user-add-url <url> [name]\n"
            "  iptv_fetch.py user-del-url <url>\n"
        )
        return 2
    cmd = args[0]
    try:
        if cmd == "categories" and len(args) == 3:
            return 0 if cmd_categories(args[1], Path(args[2]), refresh=refresh) else 1
        if cmd == "list" and len(args) == 4:
            return 0 if cmd_list(args[1], args[2], Path(args[3]), refresh=refresh) else 1
        if cmd == "epg" and len(args) == 4:
            write_atomic(Path(args[3]), "")
            return 1
        if cmd == "user-add-url" and len(args) in (2, 3):
            return 0 if cmd_user_add_url(args[1], args[2] if len(args) == 3 else "") else 1
        if cmd == "user-del-url" and len(args) == 2:
            return 0 if cmd_user_del_url(args[1]) else 1
        if cmd == "usuario" and len(args) == 2:
            return 0 if cmd_list("usuario", "all", Path(args[1]), refresh=refresh) else 1
        return 2
    except Exception as exc:
        sys.stderr.write(f"iptv_fetch error ({cmd}): {exc}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
