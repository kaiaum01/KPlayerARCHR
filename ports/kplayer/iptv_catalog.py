"""Import text catalogs from URLs supplied by the user."""

import hashlib
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlsplit


def _parse_channels(text, valid_url):
    channels = []
    item = None
    for raw in text.splitlines():
        key, _, value = raw.strip().partition(":")
        value = value.strip()
        if key == "canal":
            item = {"name": value, "group": "Canais", "logo": "", "url": "", "id": ""}
            channels.append(item)
        elif item is not None and key == "categoria" and value:
            item["group"] = f"{value}"
        elif item is not None and key == "logo" and valid_url(value):
            item["logo"] = value
        elif item is not None and key == "fonte" and not item["url"] and valid_url(value):
            item["url"] = value
    return [item for item in channels if item["name"] and item["url"]]


def _movie_url(fields, bases, valid_url):
    for language in ("dub", "leg"):
        for field in fields:
            key, _, sources = field.partition("=")
            if key != language:
                continue
            for source in sources.split(","):
                url = source.strip()
                base_id, _, path = url.partition(":")
                if base_id in bases and path:
                    if not any(s in path.lower() for s in (".mp4", ".m3u8", ".mkv", ".ts", "?")):
                        path += ".mp4"
                    url = bases[base_id] + path
                if valid_url(url) and urlsplit(url).hostname != "desativado.invalid":
                    return url
    return ""


def load_catalog(url, text, fetch, valid_url, refresh):
    def read(filename):
        endpoint = urljoin(url, filename)
        key = hashlib.sha1(endpoint.encode("utf-8")).hexdigest()[:16]
        return fetch(endpoint, f"catalog_{key}.txt", ttl_seconds=3600,
                     refresh=refresh, timeout=6)

    channels = _parse_channels(text, valid_url)
    if channels:
        return channels
    path = urlsplit(url).path
    if path.endswith("/indice.txt"):
        index = text
    elif path in ("", "/"):
        index = read("indice.txt")
        if not any(line.startswith("base:") for line in index.splitlines()):
            return (_parse_channels(read("catalogo.txt"), valid_url)
                    or _parse_channels(read("canais.txt"), valid_url)
                    or None)
    else:
        return None

    bases, letters = {}, []
    for line in index.splitlines():
        if line.startswith("base:"):
            fields = line[5:].strip().split(maxsplit=1)
            if len(fields) == 2 and valid_url(fields[1]):
                bases[fields[0]] = fields[1]
        else:
            fields = line.split("\t")
            letter = fields[0].strip().upper()
            if len(fields) >= 3 and len(letter) == 1 and letter in "#ABCDEFGHIJKLMNOPQRSTUVWXYZ":
                letters.append(letter)

    if not letters:
        return None

    def load_letter(letter):
        slug = "%23" if letter == "#" else letter
        items = []
        for raw in read(f"filmes-{slug}.txt").splitlines():
            name, *fields = raw.split("\t")
            if not name.strip() or name.startswith("#"):
                continue
            stream = _movie_url(fields, bases, valid_url)
            if stream:
                items.append({"name": name.strip(), "url": stream, "logo": "",
                              "group": f"Filmes {letter}", "id": ""})
        return items

    with ThreadPoolExecutor(max_workers=4) as pool:
        return [item for batch in pool.map(load_letter, dict.fromkeys(letters)) for item in batch]
