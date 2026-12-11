# KPlayer ARCH R v0.0.2 — Notas da Release

Central de mídia portátil nativa para **Arch R (Arch Linux ARM / Wayland / PortMaster)** escrita em **C + SDL2 + libVLC ARM64**, com escala adaptativa para telas `640×480`, `720×720` e `1024×768`.

---

## Destaques da v0.0.2 (KPlayer ARCH R)

- **Correção Completa de Áudio (Arch R + Web):**
  - Detecção automática de áudio no Arch R (`PipeWire` / `PulseAudio` em `/var/run/0-runtime-dir/pulse/native`, `amem` PCM via SDL2 e `ALSA`), mantendo fallback automático para saída de áudio garantida em músicas, vídeos, rádios e IPTV.
  - Correções de reprodução de som no player Web (desbloqueio de áudio, remoção de nós duplicados de equalizador e suporte a streams HTTP).
- **Video Intro do Arch R Antes do KPlayer:**
  - Vinheta oficial com a identidade **ARCH R** (`intro.mp4` / `intro-archr.png` + áudio chime estéreo) exibida antes da tela inicial (pulável com qualquer botão/tecla).
- **Código Exclusivo para Arch R e Web:**
  - Removida a antiga versão Android do repositório, preservando todas as funções nativas, plugins libVLC autocontidos em `$GAMEDIR/lib/vlc/plugins`, `/etc` e `/usr` intocados e Mini-Player (`L3 + R3`) nos ports.

---

## Como Instalar no Arch R

### Instalação Manual (PortMaster)
1. Baixe **`KPlayer-v0.0.2-ArchR.zip`** nos anexos desta release.
2. Extraia e copie **`KPlayer.sh`** e a pasta **`kplayer/`** para `/storage/roms/ports/` (ou `/roms/ports/`, `/roms2/ports/`).
3. Abra **Ports → KPlayer** no `archr-launcher`. As artes em alta resolução ficam em `kplayer/scraper/`.

### Atualização Automática (Instalações Portáteis)
1. Conecte o console ao Wi-Fi e abra o KPlayer.
2. Pressione **`SELECT` → `[A] Verificar atualizações` → `Baixar e atualizar (sem perder dados)`**.
3. O atualizador valida o checksum SHA-256, preserva playlists, favoritos, histórico, sessão Smart Life, clima, tema e idioma, mantém o lançador `KPlayer.sh` sem alterar `gamelist.xml` e reinicia automaticamente.
*(Quando `kplayer/packaged` ou `KPLAYER_DISABLE_UPDATER=1` estiverem ativos, o player exibe `"Atualizado pelo sistema"` e respeita os updates do repositório do Arch R.)*
