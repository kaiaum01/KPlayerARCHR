# Termos de Uso e Transparência — KPlayer ARCH R v0.0.1

> **[English version below](#terms-of-use--transparency--kplayer-arch-r-v001)**

---

## 1. Natureza do Aplicativo

O **KPlayer ARCH R v0.0.1** é estritamente um **reprodutor de mídia independente** (músicas locais, vídeos locais, Rádio Online, listas IPTV e Placar da Bola) desenvolvido para consoles portáteis com **Arch R (Arch Linux ARM / Wayland / PortMaster)**, smartphones **Android (Edição Retrato)** e interface web de pré-visualização.

- O KPlayer **não hospeda, não armazena, não retransmite e não comercializa** nenhum canal de TV, filme, série ou estação de rádio.
- O aplicativo funciona exclusivamente como cliente reprodutor (*player*) de arquivos locais do usuário e endereços públicos informados ou consultados na internet.

## 2. Origem dos Dados de IPTV e Rádio Online

Com total compromisso com a **transparência** perante o usuário:

- **IPTV Exclusivo por Links do Usuário:** O KPlayer **não inclui catálogos prontos de canais, filmes, séries ou conteúdo adulto**. O módulo de IPTV reproduz exclusivamente os links diretos (`.m3u`, `.m3u8`, streams HTTP/HTTPS) e arquivos de playlist adicionados pelo próprio usuário.
- **Rádio Online:** Consulta o diretório comunitário aberto **Radio-Browser** (`radio-browser.info`), além das rádios adicionadas localmente em `radios_usuario/`.
- A disponibilidade, qualidade, continuidade ou remoção de qualquer transmissão externa depende exclusivamente dos respectivos servidores de terceiros ou dos links fornecidos pelo usuário.

## 3. Direito do Usuário de Usar Seus Próprios Links e Listas

Todo usuário do KPlayer tem **total direito e liberdade** para adicionar, editar ou remover **seus próprios links e arquivos pessoais**:

- **IPTV do Usuário:**
  - Digite ou cole qualquer link `.m3u`, `.m3u8` ou stream direto pelo **teclado virtual na tela** (Arch R, salvo localmente em `ports/kplayer/iptv_usuario/playlists.txt`) ou pelo **teclado nativo / importação `.m3u`** no KPlayer Android; ou
  - Copie seus próprios arquivos `.m3u`, `.m3u8` ou `.txt` diretamente para a pasta `ports/kplayer/iptv_usuario/` no cartão SD.
- **Rádios do Usuário:**
  - Copie seus próprios arquivos `.pls`, `.m3u`, `.m3u8` ou `.asx` para a pasta `ports/kplayer/radios_usuario/`.

## 4. Aviso de Transparência no Player

Antes de entrar nas funções de **IPTV** ou **Rádio Online**, o KPlayer exibe uma **Tela de Aviso de Transparência** relembrando:
1. Que o IPTV reproduz apenas os links e listas inseridos pelo usuário, sem catálogos internos pré-carregados, e a Rádio Online consulta o diretório aberto Radio-Browser;
2. Que o usuário sempre tem o direito de inserir seu próprio link ou playlist local;
3. Que o usuário pode ler estes Termos completos a qualquer momento (botão **Y** no aviso, nas Boas-Vindas ou em **Opções → Termos de uso**).

## 5. Responsabilidade e Privacidade

- O usuário é o único responsável pelos arquivos locais e pelos links de playlists que optar por adicionar ao reprodutor, devendo utilizar apenas conteúdos que tenha direito de acessar.
- Nenhuma mídia pessoal ou lista privada do usuário é enviada para servidores do projeto. Idioma, tema, favoritos e playlists do usuário ficam armazenados localmente.
- Quando conectado à internet e com a opção habilitada, o KPlayer pode consultar `ip-api.com` apenas para exibir a cidade aproximada no cabeçalho.

## 6. Licença e Afiliação

- O código original da interface do KPlayer é distribuído sob licença **GPL-2.0-or-later** ([LICENSE](LICENSE)), sem garantia, nos limites das licenças aplicáveis.
- Componentes de terceiros (VLC/libVLC, SDL2, stb e fontes) mantêm suas respectivas licenças listadas em [THIRD_PARTY.md](THIRD_PARTY.md).
- KPlayer é um projeto independente, sem afiliação oficial com VideoLAN, PortMaster, Radio-Browser ou SofaScore.

---

# Terms of Use & Transparency — KPlayer ARCH R v0.0.1

## 1. Nature of the Application

**KPlayer ARCH R v0.0.1** is strictly an **independent media player** (local music, local video, Online Radio, user IPTV playlists, and Placar da Bola) built for handheld consoles running **Arch R (Arch Linux ARM / Wayland / PortMaster)**, **Android smartphones (Portrait Edition)**, and web preview interface.

- KPlayer **does not host, store, rebroadcast, or sell** any TV channel, movie, series, or radio stream.
- The software acts solely as a client media player for local files and user-provided or open-directory stream URLs.

## 2. Origin of IPTV and Radio Data

With complete **transparency** toward every user:

- **User-Links-Only IPTV:** KPlayer **includes no built-in TV, movie, series, or adult catalogs**. The IPTV screen plays exclusively the links and playlists added by the user.
- **Online Radio:** Queries the open community directory **Radio-Browser** (`radio-browser.info`), plus user-added local stations in `radios_usuario/`.
- Availability, quality, and uptime of any external stream depend solely on the respective servers or links supplied by the user.

## 3. Your Right to Use Your Own Links & Playlists

Every KPlayer user has the **full right and freedom** to add, edit, or remove **their own personal links and playlist files**:

- **User IPTV:**
  - Enter any `.m3u` / `.m3u8` / direct stream URL using the **on-screen virtual keyboard** (saved locally in `ports/kplayer/iptv_usuario/playlists.txt`) or the **native keyboard / `.m3u` file import** on KPlayer Android; or
  - Drop local `.m3u`, `.m3u8`, or `.txt` files into `ports/kplayer/iptv_usuario/`.
- **User Radio:**
  - Drop local `.pls`, `.m3u`, `.m3u8`, or `.asx` files into `ports/kplayer/radios_usuario/`.

## 4. In-App Transparency Notice

Before entering **IPTV** or **Online Radio**, KPlayer displays a **Transparency Notice screen** clearly informing the user that:
1. IPTV plays only user-supplied links and playlists (no built-in catalogs) and Online Radio queries Radio-Browser;
2. The user always has the right to add their own links or local playlists;
3. These full Terms can be reviewed anytime (press **Y** on the notice screen, Welcome screen, or via **Settings → Terms of use**).

## 5. Responsibility, Privacy & License

- Users are solely responsible for local files and custom links they choose to load and should only access content they are authorized to play.
- No personal media or user playlists are uploaded to project servers. Preferences, favorites, and user playlists stay local.
- Original KPlayer code is licensed under **GPL-2.0-or-later** ([LICENSE](LICENSE)) without warranty. Third-party notices appear in [THIRD_PARTY.md](THIRD_PARTY.md). Independent project, unaffiliated with VideoLAN, PortMaster, Radio-Browser, or SofaScore.
