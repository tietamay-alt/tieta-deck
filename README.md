<p align="center"><img src="icone.png" width="110" alt="Tieta Deck"></p>

# Tieta Deck

**O "Stream Deck" de graça, na tela do PC ou no celular.** Feito para a minha live e aberto para quem quiser usar.

Não é todo mundo que tem um Stream Deck. O Tieta Deck é um painel de botões que roda no navegador: cada som,
vídeo ou GIF que você solta numa pasta vira um botão. Clicou, toca na live (pelo OBS) e no seu fone.

- 🔊 **Sons e memes**: cada arquivo vira um botão com emoji (ou com a imagem que você escolher).
- 🎬 **Vídeos e GIFs** aparecendo na tela da live, com o som.
- ⭐ **Favoritos**, busca, teclas `1`–`0` para os 10 primeiros e `Esc` para parar tudo.
- 📱 **Celular como controle**: abre o painel no celular (mesmo Wi-Fi) e manda foto/som/vídeo do celular direto pra live.
- 🎛️ **Aba live**: troca de cena, muta o mic, grava, salva o replay e dá play/pause na música (fala com o OBS).
- 🌄 **Fundos animados**: troca o fundo da live e a velocidade dele sem piscar a tela.
- 💸 **Memes pagos** (opcional): quem manda um Super Chat no YouTube com `!codigo` na mensagem toca o meme na live.

Tudo roda **no seu PC**. O código é aberto justamente para você ver que não tem vírus: são poucos arquivos de
Python e HTML, dá para ler cada um. Nada é enviado para a internet (a única exceção é a função de memes pagos, que lê
o chat público da sua live com o `yt-dlp`).

## O que precisa

- **Windows 10 ou 11**
- **Python 3.10 ou mais novo** ([python.org](https://www.python.org/downloads/)). Na instalação, marque **"Add python.exe to PATH"**.
- **OBS Studio 28 ou mais novo** (para levar os memes para a live)
- *Opcional:* **ffmpeg**, só para as miniaturas e a geração de fundos animados (`winget install ffmpeg`)

## Instalar (2 cliques)

1. Aqui no GitHub, clique em **Code → Download ZIP** e extraia numa pasta (ex.: `Documentos\Tieta Deck`).
2. Dê dois cliques em **`INICIAR Tieta Deck.bat`**.
   Na primeira vez ele prepara tudo sozinho (1–2 minutos) e abre o painel no navegador: `http://localhost:8765/`

Para abrir de novo depois, é só o mesmo arquivo.

## Colocar seus sons e vídeos (pelo próprio painel)

- **➕ adicionar som/vídeo**: escolha um ou vários arquivos e eles viram botões na aba aberta.
  Ou simplesmente **arraste os arquivos** do Windows para a janela do painel.
- **🗂 nova aba**: cria uma aba nova (memes, risadas, entradas, o que quiser).
- **✏️ editar** (em cada botão): muda o **nome**, escolhe o **emoji** numa grade (ou cola qualquer emoji) ou usa
  **uma imagem sua** como ícone. "🎲 adivinhar pelo nome" volta ao automático.
- **🗑**: apaga o botão (o arquivo vai para a Lixeira, dá para recuperar).

| Tipo | Formatos |
|---|---|
| Som | `.mp3` `.wav` `.ogg` `.m4a` |
| Vídeo | `.mp4` `.webm` `.mov` |
| Imagem / GIF | `.gif` `.png` `.jpg` `.webp` |

**Ícone automático:** todo som novo já ganha um emoji pelo nome do arquivo (são mais de 300 palavras em português e
inglês: "risada" vira 😂, "explosão" 💥, "gato" 🐱, "gta" 🚗, "bom dia" 🌞...). Vídeos e GIFs mostram uma imagem
deles mesmos. Dica: dê nomes claros aos arquivos, que o ícone já sai certo.

Os arquivos ficam em `dados\midia\` (cada pasta é uma aba), então dá para organizar pelo Explorer também.

## Levar para a live (OBS)

1. No OBS, adicione uma fonte **Navegador** (Browser) na sua cena, por cima de tudo.
2. URL: `http://localhost:8765/overlay` · Largura `1920` · Altura `1080`
3. Marque **"Controlar áudio pelo OBS"**, para o som dos memes aparecer no mixer do OBS e ir para a live.
4. Repita a fonte (ou copie e cole como referência) nas outras cenas.

O que o público vê é só esse overlay. O painel de botões é só seu: deixe ele numa tela que não é capturada, ou no celular.

## Usar no celular

Com o PC e o celular no **mesmo Wi-Fi**, abra no celular `http://IP-DO-SEU-PC:8765/`.
Para achar o IP: no Windows, abra o Prompt de Comando e digite `ipconfig` (o "Endereço IPv4", algo como `192.168.0.10`).
Se não abrir, o Firewall do Windows pode estar bloqueando: permita o Python em redes privadas.

> Qualquer pessoa no mesmo Wi-Fi consegue abrir o painel. Em rede de casa tudo bem; em rede pública, não deixe ele aberto.

## Aba 🎛️ live (controlar o OBS)

1. No OBS: **Ferramentas → Configurações do servidor WebSocket → Ativar servidor WebSocket**.
2. Pronto: o Tieta Deck lê a senha sozinho das configurações do OBS (no mesmo PC).

Se o seu microfone no OBS tiver outro nome, ou se quiser mudar qualquer coisa, copie `config.exemplo.json` para
`config.json` e edite:

| Campo | Para que serve |
|---|---|
| `obs_mics` | nomes das fontes de microfone que o botão 🎙️ muta |
| `obs_celular` | uma fonte ou grupo que o botão 📱 liga e desliga na cena atual |
| `obs_cenas_ocultas` | cenas que não devem virar botão |
| `obs_senha` | só se o OBS estiver em outro PC (senão fica vazio) |
| `porta` / `pasta_dados` | trocar a porta ou guardar os dados em outra pasta |

## Aba 🌄 fundos animados

1. No OBS, crie uma fonte **Navegador** chamada **`Fundo animado`**, URL `http://localhost:8765/fundo-player`, 1920x1080, atrás de tudo.
2. Solte vídeos (`.mp4`, `.webm`, `.mov`) ou um `.zip` de camadas de **parallax** (itch.io, OpenGameArt) em
   `dados\fundos\SOLTE AQUI (zip ou mp4)`. Em poucos minutos vira um fundo em loop na aba 🌄 (precisa do ffmpeg).
3. Clique para trocar; a barra muda a velocidade na hora, sem piscar a live.

Confira a licença de cada fundo antes de usar na live.

## 💸 Memes pagos (opcional)

1. No `config.json`, ponha o link da sua live em `link_da_live` (ex.: `https://www.youtube.com/@SEU_CANAL/live`).
2. No painel, ligue **💸 memes pagos**.
3. Quem mandar um Super Chat (ou Super Sticker) com `!codigo` na mensagem, e valor igual ou maior que o preço,
   toca o meme na live com o nome de quem pagou. Um por vez: os outros entram na fila.

Os códigos e preços ficam em `dados\cardapio.json` (gerado sozinho a partir das abas `videos` e `caros` e dos sons com estrela).
Preços padrão: vídeo R$ 5,00, som R$ 2,50, aba `caros` R$ 10,00 (mude em `precos` no `config.json`).

## Iniciar junto com o Windows (opcional)

Aperte `Win + R`, digite `shell:startup` e coloque ali um **atalho** para o `INICIAR Tieta Deck.bat`.

## Direitos autorais dos memes

O Tieta Deck não vem com nenhum som ou vídeo: você usa os seus. Cuidado com música e trechos protegidos na live
(o YouTube pode silenciar ou derrubar o vídeo).

## Licença

[MIT](LICENSE): pode usar, mudar e compartilhar, inclusive em live monetizada. Só mantenha o aviso da licença.

Feito por **[Tieta May](https://www.youtube.com/@TietaMay)** com ajuda do Claude (Anthropic). Se te ajudou, passa lá no canal. 💚
