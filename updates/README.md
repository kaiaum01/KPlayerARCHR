# KPlayer ARCH R — Auto-Update Channel (`updates/`)

Esta pasta é o canal oficial de **Auto-Update** do **KPlayer ARCH R** (Arch R, Android e Web).

## Como funciona a cada nova versão

1. Atualize a versão em `source/version.h` (por exemplo, de `0.0.1` para `0.0.2`), `package.json` e `android/app/build.gradle.kts`, e faça commit/push na branch `main` (ou crie a tag `v0.0.2`).
2. O workflow automático `.github/workflows/auto-update.yml`:
   - Compila **KPlayer ARCH R** (`KPlayer-vX.Y.Z-ArchR.zip` + `.sha256`) e **KPlayer Android** (`KPlayer-vX.Y.Z-Android.apk` + `.sha256`).
   - Copia os pacotes compilados para `updates/vX.Y.Z/`.
   - Atualiza `updates/latest.json` e `updates/history.json` apontando para os downloads da pasta `updates/` no GitHub.
   - Faz commit automático na pasta `updates/` (`[skip ci]`).
3. Ao iniciar uma instalação do KPlayer ARCH R (exceto quando empacotado com `packaged` / `KPLAYER_DISABLE_UPDATER=1`), o app consulta `updates/latest.json`:
   - Se encontrar uma versão maior, exibe o aviso **Nova versão disponível** na barra superior.
   - Ao abrir **Opções (`SELECT`) → Verificar atualizações**, o app baixa o pacote desta pasta, valida a integridade (SHA-256), **mantém todos os dados, favoritos, playlists e histórico do usuário** e reinicia automaticamente na nova versão.

## Dados do usuário preservados durante o update
- `iptv_usuario/` (playlists `.m3u`/`.m3u8` e URLs do usuário)
- `radios_usuario/` (rádios `.pls` do usuário)
- `midias/` (mídias locais)
- `settings.cfg`, `preferences.cfg`, `weather.cfg`, `news.cfg`, `history.txt`, `favorites.txt`, `radio-favorites.tsv`, `resume.cfg`, `tuya_user.txt` e `tuya_session.json`
- Preferências e histórico salvos no navegador/Android
