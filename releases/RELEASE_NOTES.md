# KPlayer ARCH R v0.0.1 — Notas da Release

Central de mídia portátil nativa para **Arch R (Arch Linux ARM / Wayland / PortMaster)** escrita em **C + SDL2 + libVLC ARM64**, com escala adaptativa para telas `640×480`, `720×720` e `1024×768`.

---

## Destaques da v0.0.1 (KPlayer ARCH R)

- **Base 100% Arch R (Wayland/Sway + PipeWire + PortMaster):**
  - Desconexão completa de caminhos e ganchos legados do dArkOS/EmulationStation.
  - `SDL_VIDEODRIVER=wayland` automático sob `sway`, descoberta do PortMaster em `/storage/roms/ports/PortMaster` (`mod_ArchR.txt`) e tema **Oceano Profundo** ativado automaticamente na primeira inicialização.
- **libVLC Autocontido & Sistema Intacto (`/etc` e `/usr`):**
  - Prioriza `$GAMEDIR/lib/vlc/plugins` e `$GAMEDIR/share/vlc` com fallback para `/usr/lib/vlc/plugins`.
  - Nenhuma escrita em `/etc` ou `/usr`. O Mini-Player (`L3 + R3`) opera de forma isolada nos ports abertos pelo Gerenciador de Arquivos (`--bg-audio`).
- **Pastas Nativas, Modo Distro e Atualizador do Sistema:**
  - Lê `/roms/music` e `/roms/mplayer` além de `bgmusic` e `videos`.
  - Empacotamento `--distro` (`-DKPLAYER_DISTRO_EDITION`) e flag `KPLAYER_DISABLE_UPDATER=1` / `kplayer/packaged` prontos para inclusão na imagem do Arch R.

---

## Como Instalar no Arch R

### Instalação Manual (PortMaster)
1. Baixe **`KPlayer-v0.0.1-ArchR.zip`** nos anexos desta release.
2. Extraia e copie **`KPlayer.sh`** e a pasta **`kplayer/`** para `/storage/roms/ports/` (ou `/roms/ports/`, `/roms2/ports/`).
3. Abra **Ports → KPlayer** no `archr-launcher`. As artes em alta resolução ficam em `kplayer/scraper/`.

### Atualização Automática (Instalações Portáteis)
1. Conecte o console ao Wi-Fi e abra o KPlayer.
2. Pressione **`SELECT` → `[A] Verificar atualizações` → `Baixar e atualizar (sem perder dados)`**.
3. O atualizador valida o checksum SHA-256, preserva playlists, favoritos, histórico, sessão Smart Life, clima, tema e idioma, mantém o lançador `KPlayer.sh` sem alterar `gamelist.xml` e reinicia automaticamente.
*(Quando `kplayer/packaged` ou `KPLAYER_DISABLE_UPDATER=1` estiverem ativos, o player exibe `"Atualizado pelo sistema"` e respeita os updates do repositório do Arch R.)*
