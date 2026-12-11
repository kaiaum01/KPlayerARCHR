# Controls / Controles — KPlayer ARCH R v0.0.2

**English:** **B** confirms/opens and **A** goes back/cancels. **SELECT** opens or closes contextual Settings. **START** pauses/resumes active media. Tactile click sounds play on button presses (toggleable under **SELECT → Sons das teclas**).

**Português:** **B** confirma/abre e **A** volta/cancela. **SELECT** abre ou fecha as Opções contextuais. **START** pausa/retoma a mídia ativa. Cliques táteis sonoros acompanham a navegação (podem ser ligados/desligados em **SELECT → Sons das teclas**).

| Screen / Tela | Buttons / Botões |
| --- | --- |
| **Welcome / Boas-vindas** | Up/down switches between Language and the **18 Theme color dots**; left/right (or L1/R1) picks language or live theme; B saves and continues; Y opens Terms / Cima/baixo alterna entre Idioma e as **18 bolinhas de Tema**; esquerda/direita (ou L1/R1) escolhe idioma ou tema ao vivo; B salva e continua; Y abre os Termos |
| **Commands Tutorial / Tutorial de Comandos** | Shown automatically on first launch (and anytime via `SELECT → Rever comandos`). Press B, A, X, or Y to continue / Exibido na primeira inicialização (e em `SELECT → Rever comandos`). Pressione B, A, X ou Y para continuar |
| **Post-Update Changelog / Novidades da Versão** | Shown once automatically after every update. Press B to mark version as seen and enter Home / Exibido uma única vez após cada atualização. Pressione B para continuar à tela inicial |
| **Transparency Notice / Aviso de Transparência** | Shown before entering Online Radio or IPTV: B agrees and continues; Y opens full Terms; A returns / Exibido antes de Rádio Online ou IPTV: B concorda e continua; Y abre os Termos completos; A volta |
| **Dashboard / Tela Inicial** | D-pad navigates the tiles (**Music & Videos**, Files, Online Radio, IPTV, **News & Placar**, **Smart Home**); **B** opens; **X** opens the **Open-Meteo Weather app**; **Y** or **SELECT** opens General Settings / Direcional navega pelos cards (**Músicas e Vídeos**, Arquivos, Rádio Online, IPTV, **Notícias & Placar**, **Casa Smart**); **B** abre; **X** abre o **app de Clima Open-Meteo**; **Y** ou **SELECT** abre Configurações gerais |
| **Weather / Clima Open-Meteo** | Up/down selects location option or city search result; B confirms / opens virtual keyboard for manual city search; Y refreshes forecast; A returns Home / Cima/baixo escolhe opção ou cidade; B confirma / abre teclado virtual para busca manual; Y atualiza previsão; A volta à tela inicial |
| **Music / Música** | **Y** opens Lyrics (`.LRC`); **X** switches Queue / Folder; **B** pauses in Lyrics or plays selected track; left/right seeks ±10s; **L1/R1** previous/next track; **START** pauses; **SELECT** opens Music Options / **Y** abre Letras; **X** alterna Fila/Pasta; **B** pausa nas letras ou toca seleção; esquerda/direita avança ±10s; **L1/R1** troca faixa; **START** pausa; **SELECT** abre Opções de Música |
| **Screensaver / Protetor de Tela (10 Visualizers)** | Activates automatically after **30s** idle (default) during Music or Online Radio. **L1 / R1** cycles the **10 audio-reactive visualizers + Auto** live; **X** toggles synced Lyrics overlay; **Y** toggles Clock/Date/Weather overlay; **START** pauses/resumes; any other button exits cleanly / Ativa após **30s** (padrão) em Música ou Rádio. **L1 / R1** troca entre os **10 visualizadores + Automático** ao vivo; **X** liga/desliga Letras; **Y** liga/desliga Relógio/Data/Clima; **START** pausa/retoma; qualquer outra tecla sai |
| **Video / Vídeo** | B pauses; A stops and returns; X toggles OSD controls; SELECT opens Video Options (Speed, Aspect Ratio, Repeat); left/right seeks ±10s; L1/R1 changes media; L2/R2 seeks ±5s / B pausa; A encerra e volta; X oculta/mostra controles; SELECT abre Opções de Vídeo; esquerda/direita busca ±10s; L1/R1 troca mídia; L2/R2 busca ±5s |
| **Library / Biblioteca (`Músicas e Vídeos`)** | Dedicated folders: `/roms(2)/music`, `/roms(2)/bgmusic` (audio) and `/roms(2)/mplayer`, `/roms(2)/videos` (video). B opens/plays; A returns; left/right switches filter; Y refreshes / B abre/toca; A volta; esquerda/direita muda filtro; Y atualiza |
| **File Manager / Gerenciador de Arquivos (`Arquivos`)** | Full root (`/`) explorer + **PDF Reader (`PdfCraft`)** + **Text Editor** + **`.sh`/Executable launcher** (choose **`Executar com Mini-Player KPlayer (L3 + R3)`** or **`Executar sem Mini-Player (padrão)`**) + **Media/M3U8/Radio** + **7-Zip**: **B** opens folder/PDF/archive/media, prompts Run with/without Mini-Player on `.sh`/ELF, or edits text; **X** Actions Menu; **START** saves in Text Editor; **Y** multi-select; **L1** Quick Roots; **R1** paste; **A** back/cancel / Explorador da raiz (`/`) + **Leitor de PDF (`PdfCraft`)** + **Editor de Texto** + **Lançador `.sh`/ELF** + **7-Zip** |
| **In-Port Mini-Player (`L3 + R3`)** | Available inside ports launched from `Arquivos` (`./kplayer --bg-audio` + `libkp_overlay.so`), with zero `/etc` or `/usr` modification on Arch R. Hidden until **L3 + R3** (`F8`) is pressed: **Up / Down** selects row, **Left / Right** adjusts volume/brightness, **B / START** confirms, **R2 / L2** next/prev track, **A** or **L3 + R3** hides / Disponível nos ports abertos pelo `Arquivos` sem modificar `/etc` ou `/usr` no Arch R. Pressione **L3 + R3** (`F8`) para abrir/ocultar |
| **Online Radio / Rádio Online** | Up/down selects station; left/right changes category; B plays/pauses; X favorites; Y refreshes; L1/R1 previous/next station; SELECT opens Radio Options; A returns / Cima/baixo escolhe estação; esquerda/direita muda categoria; B toca/pausa; X favorita; Y atualiza; L1/R1 troca estação; SELECT abre Opções de Rádio; A volta |
| **IPTV (Meus Links)** | Up/down selects group or link; B opens/plays or adds a link; X favorites or opens link keyboard; Y refreshes; SELECT opens IPTV Options; A goes back one level / Cima/baixo escolhe grupo ou link; B abre/reproduz ou adiciona link; X favorita ou abre teclado de URL; Y atualiza; SELECT abre Opções de IPTV; A volta um nível |
| **Settings / Opções (`SELECT`)** | General Settings include **`Mini-Player nos ports (L3+R3)`**, **`[A] Verificar atualizações`** (shows `Atualizado pelo sistema` when packaged for Arch R), and **`Sair`**. Up/down selects; B confirms/toggles; A or SELECT closes |

## GPTOKEYB Profile (`ports/kplayer/kplayer.gptk`)

| GPTOKEYB key | Console button |
| --- | --- |
| Backspace | A |
| Enter | B |
| Space | X |
| M | Y |
| Tab | START |
| F1 | SELECT |
| Arrow keys | D-pad |
| Q / E | L1 / R1 |

Keyboard `Escape` remains an emergency exit for desktop testing and is not mapped to `SELECT`.
