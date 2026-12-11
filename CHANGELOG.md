# Changelog — KPlayer ARCH R

## v0.0.2 — Áudio Corrigido, Video Intro Arch R e Código Exclusivo para Console/Web

- **Correção Completa de Áudio (`source/pcm_audio.h`, `source/dynamic.h`, `source/sfx.h`, `source/kplayer.c`, `ports/KPlayer.sh`, `src/App.tsx`, `src/components/VideoScreen.tsx`):**
  - Nativo Arch R: detecção dinâmica e automática de saída de áudio funcional (PulseAudio / PipeWire via `/var/run/0-runtime-dir/pulse/native` ou `/run/user/$UID/pulse/native`, `amem` via SDL2 PCM e ALSA) com fallback imediato se `amem` não receber samples de um stream, garantindo som em músicas, vídeos, rádios e IPTV.
  - Web Preview: `AudioContext` desbloqueado sob demanda, sem duplicação de `MediaElementAudioSourceNode`, sem envio de `crossOrigin="anonymous"` desnecessário quando o EQ está desligado, `muted = false` garantido em áudio/vídeo e roteamento automático de streams HTTP via `/api/stream`.
- **Video Intro Oficial do Arch R Antes do KPlayer (`ports/kplayer/intro.mp4`, `ports/kplayer/intro-archr.png`, `ports/kplayer/intro-chime.wav`, `source/splash.h`, `src/components/IntroVideoOverlay.tsx`):**
  - Exibe uma vinheta animada de ~2,9s com a arte oficial **ARCH R** e chime PCM estéreo antes de iniciar o menu principal do KPlayer (pode ser pulada pressionando `B`, `A`, `START` ou clicando em *Pular Intro*).
- **Remoção da Versão Android:**
  - Removidos todos os arquivos, builds Gradle, workflows e componentes da edição Android, mantendo o código enxuto e focado exclusivamente no **Arch R** e **Web Preview**.

## v0.0.1 — Edição Inicial Dedicada ao Arch R

- **Arquitetura Nativa para Arch R (`ports/KPlayer.sh`, `ports/KPlayer (Beta).sh`, `source/kplayer.c`, `source/kp_overlay.c`):**
  - Remoção completa de todas as dependências, caminhos e injeções legadas do dArkOS / Debian / EmulationStation / `/etc/ld.so.preload` / `oga_events`.
  - Suporte nativo ao Wayland (`sway`) via `SDL_VIDEODRIVER=wayland` quando `WAYLAND_DISPLAY` está definido (sem forçar `kmsdrm`) e escala adaptativa para `640×480` (R36S), `720×720` (R36 Plus) e `1024×768` (RG43V PRO).
  - Descoberta do PortMaster em `/storage/roms/ports/PortMaster` com suporte a `mod_ArchR.txt` e áudio dinâmico PipeWire / PulseAudio / ALSA.
- **libVLC Autocontido no Port (`$GAMEDIR/lib/vlc/plugins`):**
  - Prioriza os plugins locais empacotados junto ao port (`VLC_PLUGIN_PATH="$GAMEDIR/lib/vlc/plugins"` e `VLC_DATA_PATH="$GAMEDIR/share/vlc"`), com fallback apenas para `/usr/lib/vlc/plugins`.
- **Respeito Total ao Sistema Arch R (`/etc` e `/usr` intocados):**
  - Removida toda escrita em `/etc/ld.so.preload`, serviços systemd globais e arquivos de sistema do host.
  - Mini-Player (`L3 + R3`) preservado de forma limpa nos ports lançados pelo Gerenciador de Arquivos (`./kplayer --bg-audio` + `libkp_overlay.so`), com alternância em **`SELECT → Opções → Mini-Player nos ports (L3+R3)`**.
- **Pastas de Mídia, Modo Distro e Atualizador Desligável (`source/music_browser.h`, `source/iptv.h`, `source/updater.h`, `tools/package_release.py`):**
  - Leitura nativa de `/roms/music` e `/roms/mplayer` além de `/roms(2)/bgmusic`, `/roms(2)/videos` e `/storage/roms/*`.
  - Suporte a `-DKPLAYER_DISTRO_EDITION` e `--distro` (`KPlayer-v0.0.1-ArchR-Distro.zip`) e remoção completa de catálogos prontos de IPTV, mantendo exclusivamente **Links do Usuário (`.m3u` / `.m3u8` / streams diretos)** e Radio-Browser.
  - Suporte a `KPLAYER_DISABLE_UPDATER=1` e ao arquivo marcador `kplayer/packaged`, exibindo `"Atualizado pelo sistema"` no menu de atualizações.
- **Tema Automático & Recursos Preservados (`source/themes.h`, `source/onboarding.h`):**
  - Ativação automática do tema **Oceano Profundo** na primeira inicialização (com troca livre entre todos os 18 temas), 6 idiomas com adaptação regional, 10 visualizadores WMP, Rádio Online, IPTV por links do usuário, Notícias & Placar, Clima Open-Meteo, Casa Smart (Smart Life QR Code US), Leitor de PDF (`PdfCraft`), Editor de Texto, 7-Zip (`7zzs`) e Transferência Wi-Fi.
