<p align="center">
  <img src="docs/images/banner.svg" alt="KPlayer ARCH R v0.0.2 — Central de Mídia Portátil" width="100%" />
</p>

<h1 align="center">KPlayer ARCH R v0.0.2</h1>

<p align="center">
  <strong>Central de mídia portátil nativa para Arch R (Arch Linux ARM / Wayland / PortMaster — C + SDL2 + libVLC ARM64)</strong><br />
  Músicas e Vídeos (.LRC) · Arquivos + PDF (PdfCraft) + Editor + .sh + 7-Zip · Mini-Player nos Ports (L3+R3) · 10 Visualizadores · 18 Temas · Rádio · IPTV (Seus Links) · Notícias · Clima · Casa Smart · Placar
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="docs/INSTALL.md">Instalação (Arch R)</a> ·
  <a href="docs/CONTROLS.md">Controles</a> ·
  <a href="docs/MEDIA.md">Mídias e Letras</a> ·
  <a href="docs/BUILD.md">Compilação</a> ·
  <a href="TERMS.md">Termos e Transparência</a> ·
  <a href="CHANGELOG.md">Changelog</a> ·
  <a href="releases/RELEASE_NOTES.md">Notas da Release v0.0.2</a> ·
  <a href="THIRD_PARTY.md">Licenças</a>
</p>

---

## Novidades da v0.0.2 (KPlayer ARCH R)

- **Áudio Corrigido (Arch R Nativo + Web):**
  - Seleção dinâmica da saída de áudio funcional (`PipeWire` / `PulseAudio` em `/var/run/0-runtime-dir/pulse/native`, `amem` via SDL2 PCM e `ALSA`) com fallback automático para garantir som em músicas, vídeos, rádios e IPTV.
  - Player Web corrigido (áudio/vídeo desmutados, eliminação de duplicação no equalizador Web Audio e roteamento seguro para transmissões HTTP).
- **Video Intro Oficial do Arch R Antes do KPlayer:**
  - Vinheta animada (~2,9s) com a arte **ARCH R** e chime PCM estéreo (`intro.mp4` / `intro-archr.png` + `intro-chime.wav`) reproduzida antes do menu principal e pulável a qualquer momento.
- **Versão Android Removida · Base Focada no Arch R:**
  - Removida a antiga versão Android do código-fonte mantendo intactos a integração nativa com `sway` (Wayland), PortMaster em `/storage/roms/ports/PortMaster`, libVLC autocontido em `$GAMEDIR/lib/vlc/plugins`, modo `--distro` (`KPlayer-v0.0.2-ArchR-Distro.zip`), zero escrita em `/etc` ou `/usr` e tema **Oceano Profundo**.
- **Todos os Recursos do KPlayer Preservados:**
  - **6 Idiomas** (PT-BR, EN, ES, RU, FR, DE) com adaptação regional, **18 Temas**, **10 Visualizadores WMP**, **Gerenciador de Arquivos** (leitor de PDF `PdfCraft`, Editor de Texto, **7-Zip `7zzs`**), **Rádio Online**, **IPTV por Links do Usuário**, **Notícias & Placar da Bola**, **Clima Open-Meteo (`X`)**, **Casa Smart (Smart Life QR Code US)**, **Transferência Wi-Fi**, **Diagnóstico & Backups** e **Auto-Update (`updates/`)**.

---

## Instalação no Arch R (PortMaster / Wayland)

1. Baixe **`KPlayer-v0.0.2-ArchR.zip`** na aba **[Releases](../../releases)**. *(Não use o ZIP de código-fonte do GitHub como instalador.)*
2. Extraia e copie **`KPlayer.sh`** e a pasta **`kplayer/`** para `/storage/roms/ports/` (ou `/roms/ports/`, `/roms2/ports/`).
3. Coloque suas mídias nas pastas dedicadas (boot rápido — sem varrer ROMs/BIOS/saves):

| Tipo de Mídia | Pasta SD1 / Storage | Pasta SD2 | Formatos reconhecidos |
| :--- | :--- | :--- | :--- |
| **Músicas (+ `.lrc`)** | `/roms/music`, `/roms/bgmusic` | `/roms2/music`, `/roms2/bgmusic` | MP3, FLAC, OGG, WAV, M4A, AAC, OPUS |
| **Vídeos** | `/roms/mplayer`, `/roms/videos` | `/roms2/mplayer`, `/roms2/videos` | MP4, MKV, AVI, MOV, WEBM |
| **Rádios pessoais** | `ports/kplayer/radios_usuario/` | — | `.pls`, `.m3u`, `.m3u8`, `.asx` |
| **IPTV do Usuário** | `ports/kplayer/iptv_usuario/` | — | `.m3u`, `.m3u8`, `.txt` (ou link pelo teclado virtual) |

4. Abra **Ports → KPlayer** pelo `archr-launcher`.
5. Para instalações portáteis, atualize por dentro do próprio player em **`SELECT → [A] Verificar atualizações`** (desativado automaticamente quando houver `kplayer/packaged` ou `KPLAYER_DISABLE_UPDATER=1`).

> **Requisitos:** Console ARM64 (`aarch64`) com Arch R (`sway` / Wayland, `PipeWire`/`ALSA`, SDL2 e PortMaster). Veja o guia completo em [docs/INSTALL.md](docs/INSTALL.md).

---

## Controles Principais

| Botão | Ação |
| :---: | :--- |
| **Direcional** | Navegar menus, alternar abas, mudar idioma/tema ou avançar ±10s |
| **B** | Confirmar / Abrir / Tocar / Detalhes da partida |
| **A** | Voltar / Cancelar |
| **X** | Clima na Home · Fila/Pasta na música · Filtro no Placar/IPTV · Favoritar rádio · Letras no Protetor de Tela |
| **Y** | Letras na música · Atualizar dados · Relógio/Clima no Protetor de Tela · Termos nas Boas-Vindas |
| **L1 / R1** | Faixa, vídeo ou estação anterior/seguinte · Trocar Visualizador ao vivo no Protetor de Tela |
| **START** | Pausar / Retomar reprodução |
| **SELECT** | Abrir / Fechar Opções contextuais |

Veja o mapa completo tela por tela em [docs/CONTROLS.md](docs/CONTROLS.md).

---

## Transparência, Fontes Abertas e Licenças

- **Liberdade do Usuário e Fontes Abertas:** o IPTV funciona apenas com os links e playlists inseridos pelo usuário (sem catálogos prontos) e a Rádio Online usa o diretório aberto **Radio-Browser**. O KPlayer atua apenas como reprodutor, não hospeda conteúdo e exibe um **Aviso de Transparência** antes de entrar em streaming. Leia **[TERMS.md](TERMS.md)**.
- **Compilação e Empacotamento:** consulte [docs/BUILD.md](docs/BUILD.md).
- **Licença:** código original sob **GPL-2.0-or-later** ([LICENSE](LICENSE)). VLC/libVLC, SDL2, stb e fontes seguem suas licenças em [THIRD_PARTY.md](THIRD_PARTY.md) e `ports/kplayer/licencas/`.
- Projeto independente, sem afiliação com VideoLAN, PortMaster, Open-Meteo ou SofaScore.
