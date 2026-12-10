# Build and Test / Compilação e Testes — KPlayer ARCH R v0.0.1

## Arch R v0.0.1: GitHub Actions & Local Cross-Compilation

The workflow **Compilar KPlayer ARCH R** (`.github/workflows/r36s-build.yml`) cross-compiles the C/SDL2 frontend for ARM64 (`-O2 -std=gnu11 -D_FORTIFY_SOURCE=3 -Wall -Wextra -Werror`), builds `libkp_overlay.so`, fetches static ARM64 `7zzs` via `tools/fetch_7zip_arm64.sh`, runs native sanitizer & Python unit tests, packages `releases/KPlayer-v0.0.1-ArchR.zip` (with `KPlayer.sh`, `kplayer/`, and scraper artwork in `kplayer/scraper/`), and publishes the GitHub Release + `updates/` manifest automatically.

Pushing a version tag such as `v0.0.1` triggers **KPlayer ARCH R - Compilar e preparar release** (`.github/workflows/release-r36s.yml`).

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
bash tools/fetch_7zip_arm64.sh
python3 tools/package_release.py
# Or Distro Edition:
python3 tools/package_release.py --distro
```

Outputs:
- `releases/KPlayer-v0.0.1-ArchR.zip` (or `releases/KPlayer-v0.0.1-ArchR-Distro.zip`)
- `releases/KPlayer-v0.0.1-ArchR.zip.sha256`

To rebuild the full VLC core from `upstream/vlc-3.0.23.tar.xz` with `patches/kplayer-vlc.patch`:

```bash
bash build.sh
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
