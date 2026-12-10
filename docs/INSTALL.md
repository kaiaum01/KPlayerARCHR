# Instalação / Installation — KPlayer ARCH R v0.0.1

## Português

### Instalação nova no Arch R (Wayland / PortMaster)
1. Baixe **`KPlayer-v0.0.1-ArchR.zip`** na aba **Releases** do GitHub. *(Não baixe o ZIP de código-fonte do repositório como instalador.)*
2. Extraia o pacote e copie para `/storage/roms/ports/` (ou `/roms/ports/` / `/roms2/ports/`):
   - **`KPlayer.sh`** (lançador fixo sem espaços, com suporte nativo ao PortMaster em `/storage/roms/ports/PortMaster` e `mod_ArchR.txt`)
   - pasta **`kplayer/`** (binário ARM64, plugins libVLC em `lib/vlc/plugins`, sprites, fontes, scripts auxiliares e artes em `kplayer/scraper/`)
3. No Arch R, abra **Ports → KPlayer** pelo `archr-launcher`.
   - O KPlayer **nunca edita `/etc` ou `/usr`** e **nunca sobrescreve** seu `gamelist.xml`.

### Atualização automática ou pelo sistema Arch R
- **Instalações portáteis:** Conecte ao Wi-Fi e pressione **`SELECT` → `[A] Verificar atualizações` → `Baixar e atualizar (sem perder dados)`**.
- **Pacotes incluídos na imagem do Arch R:** defina `KPLAYER_DISABLE_UPDATER=1` ou crie o arquivo `kplayer/packaged` para exibir **"Atualizado pelo sistema"** no lugar do atualizador interno.

### Pastas de mídia (carregamento rápido sem sobrecarregar o console)

- **Músicas (MP3, FLAC, OGG, WAV, M4A, AAC, OPUS + letras `.LRC`)**:
  - `/roms/music` e `/roms/bgmusic` (SD1 / `/storage/roms/...`)
  - `/roms2/music` e `/roms2/bgmusic` (SD2)
- **Vídeos (MP4, MKV, AVI, WEBM, MOV)**:
  - `/roms/mplayer` e `/roms/videos` (SD1 / `/storage/roms/...`)
  - `/roms2/mplayer` e `/roms2/videos` (SD2)
- **Rádios personalizadas (`.pls`, `.m3u`, `.m3u8`, `.asx`)**: `ports/kplayer/radios_usuario/`
- **IPTV do Usuário (`.m3u`, `.m3u8`, `.txt` ou links via teclado virtual)**: `ports/kplayer/iptv_usuario/`

### Requisitos
- Console ARM64 (`aarch64`) com Arch R (`sway` / Wayland, `PipeWire`/`ALSA`, SDL2 e PortMaster) + plugins libVLC empacotados em `$GAMEDIR/lib/vlc/plugins` (com fallback para `/usr/lib/vlc/plugins`).
- Em caso de falha, consulte o log em `ports/kplayer/log.txt`.

---

## English

1. Download **`KPlayer-v0.0.1-ArchR.zip`** from GitHub **Releases**. *(Do not install the source archive.)*
2. Extract and copy **`KPlayer.sh`** and the **`kplayer/`** directory into `/storage/roms/ports/` (or `/roms/ports/`, `/roms2/ports/`).
3. Open **Ports → KPlayer** from `archr-launcher`.
   - KPlayer never modifies `/etc`, `/usr`, or your `gamelist.xml`.
   - For system-image packaging, bundle with `-DKPLAYER_DISTRO_EDITION` / `--distro` and `kplayer/packaged` (`KPLAYER_DISABLE_UPDATER=1`).
