K PLAYER — Links e Listas IPTV do Usuário
========================================

O KPlayer reproduz apenas links e listas informados por você.

1. Adicione qualquer link (URL http:// ou https:// de playlist .m3u/.m3u8 ou
   stream direto) pelo teclado virtual dentro do menu IPTV do KPlayer.
   Os links adicionados são salvos localmente em:
     ports/kplayer/iptv_usuario/playlists.txt

2. Ou copie seus arquivos .m3u, .m3u8 ou .txt para esta pasta:
     ports/kplayer/iptv_usuario/

No port completo, o mesmo menu aceita endereços de catálogos de canais e
filmes em formato de texto. O importador procura as listas no endereço
informado pelo usuário.

Formato opcional de playlists.txt (um link por linha):
  Minha Lista	https://exemplo.com/lista.m3u8
  Meu Canal	https://exemplo.com/stream.m3u8
  https://exemplo.com/outra-lista.m3u
