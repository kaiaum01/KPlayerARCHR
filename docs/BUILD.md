# Build and Test / Compilação e Testes — KPlayer ARCH R v0.0.2

## Arch R v0.0.2: GitHub Actions & Local Cross-Compilation

The workflow **Compilar KPlayer ARCH R** (`.github/workflows/r36s-build.yml`) cross-compiles the C/SDL2 frontend for ARM64 (`-O2 -std=gnu11 -D_FORTIFY_SOURCE=3 -Wall -Wextra -Werror`), builds `libkp_overlay.so`, fetches static ARM64 `7zzs` via `tools/fetch_7zip_arm64.sh`, runs native sanitizer & Python unit tests, packages `releases/KPlayer-v0.0.2-ArchR.zip` (with `KPlayer.sh`, `kplayer/`, intro media, and scraper artwork in `kplayer/scraper/`), and publishes the GitHub Release + `updates/` manifest automatically.

Pushing a version tag such as `v0.0.2` triggers **KPlayer ARCH R - Compilar e preparar release** (`.github/workflows/release-r36s.yml`).

### Compile the ARM64 Frontend Locally (Linux)

```bash
# Standard Portable Edition
aarch64-linux-gnu-gcc -O2 -std=gnu11 -D_FORTIFY_SOURCE=3 -Wall -Wextra -Werror \
  -I source -I source/include source/kplayer.c -o ports/kplayer/kplayer \
  -ldl -lpthread -lm

# Arch R Distro Edition (omits third-party IPTV catalogs; keeps User IPTV & Radio-Browser)
aarch64-linux-gnu-gcc -O2 -std=gnu11 -D_FORTIFY_SOURCE=3 -DKPLAYER_DISTRO_EDITION -Wall -Wextra -Werror \
  -I source -I source/include source/kplayer.c -o ports/kplayer/kplayer \
  -ldl -lpthread -lm
```

### Package the Arch R Installable ZIP + SHA-256

```bash
bash tools/build_libvlc_arm64.sh
bash tools/fetch_7zip_arm64.sh
python3 tools/package_release.py
# For the system image, use the Distro Edition frontend built above:
python3 tools/package_release.py --distro
```

Outputs:
- `releases/KPlayer-v0.0.2-ArchR.zip` (or `releases/KPlayer-v0.0.2-ArchR-Distro.zip`)
- `releases/KPlayer-v0.0.2-ArchR.zip.sha256`

To cross-compile locally with Zig, run `bash build.sh`. The frontend, VLC libraries, plugins, and available VLC data are staged under `output/`. For an image-managed package, `KPLAYER_DISTRO_EDITION=1 bash build.sh` disables the frontend updater. The `--distro` ZIP also adds the `packaged` marker, excludes the updater script and bundled radio presets, and includes the standard user IPTV helper with remote playlist and direct-link support. A regular ZIP can opt into system updates with `--packaged`.

### Optional IPTV catalogs in the full port

The regular ZIP can import text catalogs from user-provided links under IPTV → Meus Links IPTV or in `kplayer/iptv_usuario/playlists.txt` (one URL per line). It recognizes channel catalogs with `canal:` and `fonte:` fields, and movie catalogs with an `indice.txt` index. When given a site root, it looks for the corresponding catalog files on that host.

The `--distro` ZIP retains standard M3U/M3U8 and direct-link support. Both ZIPs exclude user playlist files and cached catalogs.

### Playback dependencies on Arch R

The local VLC bundle lives at `kplayer/lib/vlc/plugins` with data in `kplayer/share/vlc`. The minimal build omits GnuTLS and libavcodec. For HTTPS radio and common audio codecs, the launcher can select system VLC 3 with both modules, or the player can fall back to `ffmpeg` when a radio stream fails. The Radio-Browser catalog requires `curl`. For full video and IPTV codec support, include system VLC with the appropriate codecs in the image.

Check for missing plugin dependencies on the target by running this from the `kplayer` directory:

```bash
find "$PWD/lib/vlc/plugins" -name '*.so' -type f -print0 |
  while IFS= read -r -d '' plugin; do
    missing=$(LD_LIBRARY_PATH="$PWD/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" ldd "$plugin" | awk '/not found/')
    if [ -n "$missing" ]; then printf '%s\n%s\n' "$plugin" "$missing"; fi
  done
```

## Automated Tests

```bash
# Shell syntax check
bash -n ports/KPlayer.sh "ports/KPlayer (Beta).sh" build.sh tools/build_libvlc_arm64.sh

# Python unit tests (updater, launcher, Arch R system guard, scraper assets, Placar da Bola parser)
python3 -m unittest discover -s tests -p "test_*.py" -v

# Native C/SDL2 UI + ID3 tag sanitizer tests (Linux host with gcc + libsdl2)
mkdir -p output
cc -O1 -g -fsanitize=address,undefined -I source -I source/include tests/test_native.c -o output/test-native -ldl -lpthread -lm
cc -O1 -g -fsanitize=address,undefined tests/test_tags.c -o output/test-tags
ASAN_OPTIONS=detect_leaks=0 output/test-tags
(cd ports/kplayer && SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ASAN_OPTIONS=detect_leaks=0 ../../output/test-native)
```

## Web Preview & Local Server

```bash
npm install
npm run dev
```
