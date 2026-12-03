"""TIETA DECK: o 'Stream Deck' na tela. Sem programa pago, só Python.

- Painel (botões): http://localhost:8765/        -> abrir no navegador (ou no celular, no mesmo Wi-Fi)
- Para o OBS:      http://localhost:8765/overlay -> fonte 'Navegador' 1920x1080 por cima das cenas (com o som)
- Cada arquivo em dados/midia/<pasta>/ vira um botão (pasta = aba): mp3/wav/ogg = som,
  mp4/webm/gif/png/jpg = imagem/vídeo na tela com o som dele. Soltou um arquivo lá, apareceu o botão.
- Atalho: o painel aceita teclas 1-9/0 nos 10 primeiros botões da aba; 'Esc' para tudo.
"""
import json, mimetypes, re, queue, subprocess, sys, threading, time, urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

from config import PORTA, MIDIA, ICONES, EMOJIS, FAVS, CARDAPIO, PEDIDOS, LOG_PAGOS, LINK_DA_LIVE

AQUI = Path(__file__).parent
SOM = {".mp3", ".wav", ".ogg", ".m4a"}
VIDEO = {".mp4", ".webm", ".mov"}
IMAGEM = {".gif", ".png", ".jpg", ".jpeg", ".webp"}
ouvintes, trava = [], threading.Lock()
PAGO = None   # processo dos memes pagos
# som novo sem emoji escolhido: chuta pelo nome (palavra -> emoji); se nada bater, 🔊
PALPITE = [  # (pedaço do nome do arquivo, emoji): o primeiro que aparecer no nome vence
    # risada, reação
    ("risad", "😂"), ("laugh", "😂"), ("kkk", "😂"), ("haha", "😂"), ("rindo", "😂"), ("wow", "😮"), ("uau", "😮"),
    ("caramba", "😮"), ("surpres", "😮"), ("omg", "😱"), ("susto", "😱"), ("grito", "😱"), ("scream", "😱"),
    ("medo", "😨"), ("terror", "👻"), ("fantasma", "👻"), ("ghost", "👻"), ("triste", "😢"), ("sad", "😢"),
    ("chor", "😭"), ("cry", "😭"), ("raiva", "😡"), ("angry", "😡"), ("bravo", "😡"), ("bruh", "😑"), ("serio", "😐"),
    ("pensa", "🤔"), ("think", "🤔"), ("hmm", "🤔"), ("duvida", "🤔"), ("confus", "😵"), ("tont", "😵"),
    ("vergonha", "😳"), ("cringe", "😬"), ("constrang", "😬"), ("nojo", "🤢"), ("arroto", "🤢"), ("vomit", "🤮"),
    ("beijo", "😘"), ("kiss", "😘"), ("amor", "❤️"), ("love", "❤️"), ("coracao", "❤️"), ("heart", "❤️"),
    ("sono", "😴"), ("sleep", "😴"), ("ronco", "😴"), ("dorm", "😴"), ("cool", "😎"), ("estilo", "😎"),
    ("sigma", "🗿"), ("moai", "🗿"), ("chad", "🗿"), ("diabo", "😈"), ("evil", "😈"), ("anjo", "😇"), ("angel", "😇"),
    ("palhac", "🤡"), ("clown", "🤡"), ("mentira", "🤥"), ("segredo", "🤫"), ("shh", "🤫"), ("silencio", "🤫"),
    # aprovação, fracasso
    ("aplaus", "👏"), ("palma", "👏"), ("clap", "👏"), ("parabens", "🎉"), ("festa", "🎉"), ("party", "🎉"),
    ("win", "🏆"), ("vitoria", "🏆"), ("campe", "🏆"), ("ganh", "🏆"), ("victory", "🏆"), ("level", "⬆️"),
    ("erro", "❌"), ("errou", "❌"), ("fail", "❌"), ("wrong", "❌"), ("nao", "🙅"), (" no ", "🙅"), (" sim ", "👍"),
    ("yes", "👍"), (" ok ", "👌"), ("perd", "💀"), ("morte", "💀"), ("morre", "💀"), ("dead", "💀"), ("wasted", "💀"),
    ("game over", "💀"), (" rip ", "⚰️"), ("caixao", "⚰️"), ("coffin", "⚰️"),
    # sons e efeitos
    ("vine", "💥"), ("boom", "💥"), ("explos", "💥"), ("bomb", "💣"), ("tiro", "🔫"), (" gun ", "🔫"), ("shot", "🔫"),
    ("espada", "⚔️"), ("sword", "⚔️"), ("soco", "👊"), ("punch", "👊"), ("tapa", "👋"), ("slap", "👋"), ("bonk", "🔨"),
    ("whoosh", "💨"), ("swoosh", "💨"), ("vento", "💨"), ("peido", "💨"), ("fart", "💨"), (" pop ", "🫧"), ("boing", "🦘"),
    ("sino", "🔔"), ("bell", "🔔"), ("ding", "🔔"), ("sirene", "🚨"), ("alarm", "🚨"), ("alarme", "🚨"),
    ("alert", "❗"), ("aviso", "⚠️"), ("buzina", "📯"), ("horn", "📯"), ("apito", "📣"), ("record scratch", "💿"),
    ("scratch", "💿"), ("drum", "🥁"), ("tambor", "🥁"), ("bateria", "🥁"), ("violin", "🎻"), ("violino", "🎻"),
    ("guitar", "🎸"), ("piano", "🎹"), ("trompete", "🎺"), ("trumpet", "🎺"), ("sax", "🎷"), ("musica", "🎵"),
    ("song", "🎵"), ("music", "🎵"), ("cantando", "🎤"), (" sing ", "🎤"), (" tic ", "⏰"), ("relogio", "⏰"),
    ("clock", "⏰"), ("timer", "⏱️"), (" tempo ", "⏳"), ("suspense", "😰"), ("dramatic", "🎭"), ("drama", "🎭"),
    ("continua", "⏩"), ("continued", "⏩"), ("jojo", "⏩"), ("transicao", "🌀"), ("transition", "🌀"),
    ("enquanto isso", "🌀"), ("meanwhile", "🌀"), ("magic", "✨"), ("magia", "✨"), ("brilho", "✨"), ("sparkle", "✨"),
    ("telefone", "📞"), ("phone", "📞"), ("celular", "📱"), ("notifica", "📱"), ("porta", "🚪"), ("door", "🚪"),
    ("passo", "👣"), (" step ", "👣"), ("agua", "💧"), ("water", "💧"), ("chuva", "🌧️"), ("rain", "🌧️"),
    ("trov", "⚡"), ("thunder", "⚡"), ("raio", "⚡"), ("fogo", "🔥"), ("fire", "🔥"), ("quente", "🔥"),
    ("gelo", "🧊"), (" ice ", "🧊"), ("frio", "🥶"),
    # bichos
    ("cavalo", "🐴"), ("horse", "🐴"), ("gato", "🐱"), (" cat ", "🐱"), ("miau", "🐱"), ("meow", "🐱"),
    ("cachorro", "🐶"), ("dog", "🐶"), ("latido", "🐶"), ("bark", "🐶"), ("galinha", "🐔"), ("chicken", "🐔"),
    ("galo", "🐓"), ("pato", "🦆"), ("duck", "🦆"), ("quack", "🦆"), ("vaca", "🐮"), ("cow", "🐮"), ("bode", "🐐"),
    ("goat", "🐐"), ("cabra", "🐐"), ("porco", "🐷"), ("pig", "🐷"), ("macaco", "🐒"), ("monkey", "🐒"),
    ("leao", "🦁"), ("lion", "🦁"), ("lobo", "🐺"), ("wolf", "🐺"), ("cobra", "🐍"), ("snake", "🐍"),
    ("rato", "🐭"), ("mouse", "🐭"), ("sapo", "🐸"), ("frog", "🐸"), ("passaro", "🐦"), ("bird", "🐦"),
    ("capivara", "🦫"), ("abelha", "🐝"), (" bee ", "🐝"), ("mosquito", "🦟"), ("dino", "🦖"), ("dragao", "🐉"),
    ("dragon", "🐉"),
    # jogos e internet
    ("gta", "🚗"), ("minecraft", "⛏️"), ("mario", "🍄"), ("sonic", "💍"), ("zelda", "🗡️"), ("pokemon", "⚡"),
    ("pikachu", "⚡"), ("among", "📮"), (" sus ", "📮"), ("roblox", "🟥"), ("oof", "🟥"), ("fortnite", "🪂"),
    ("valorant", "🎯"), ("csgo", "🎯"), ("counter", "🎯"), (" lol ", "🎮"), ("league", "🎮"), ("xbox", "🎮"),
    ("playstation", "🎮"), ("nintendo", "🎮"), ("windows", "🪟"), ("error", "🪟"), ("discord", "💬"),
    ("mensagem", "💬"), ("message", "💬"), ("zap", "💬"), ("whatsapp", "💬"), ("tiktok", "🎵"), ("youtube", "▶️"),
    ("inscrev", "🔔"), ("subscribe", "🔔"), ("like", "👍"), ("pix", "💸"), (" doa ", "💸"),
    # coisas e pessoas
    ("dinheiro", "💰"), ("money", "💰"), ("cash", "💰"), ("rico", "🤑"), ("moeda", "🪙"), ("coin", "🪙"),
    ("faca", "🔪"), ("knife", "🔪"), ("carro", "🚗"), (" car ", "🚗"), ("moto", "🏍️"), ("aviao", "✈️"),
    ("trem", "🚂"), ("train", "🚂"), ("navio", "🚢"), ("foguete", "🚀"), ("rocket", "🚀"), ("comida", "🍔"),
    ("food", "🍔"), ("pizza", "🍕"), ("cafe", "☕"), ("coffee", "☕"), ("cerveja", "🍺"), ("beer", "🍺"),
    (" pao ", "🍞"), ("bolo", "🎂"), ("aniversario", "🎂"), ("birthday", "🎂"), ("natal", "🎄"), ("christmas", "🎄"),
    ("futebol", "⚽"), (" gol ", "⚽"), ("goal", "⚽"), ("faustao", "📺"), ("silvio", "📺"), ("jornal", "📺"),
    ("news", "📺"), (" tv ", "📺"), ("filme", "🎬"), ("movie", "🎬"), ("anime", "🍥"), ("ninja", "🥷"),
    ("robo", "🤖"), ("robot", "🤖"), (" ia ", "🤖"), ("alien", "👽"), ("ufo", "🛸"), ("zumbi", "🧟"),
    ("zombie", "🧟"), ("bebe", "👶"), ("baby", "👶"), ("vovo", "👴"), ("velho", "👴"), (" mae ", "👩"),
    (" pai ", "👨"), ("policia", "🚓"), ("police", "🚓"), ("prisao", "🚔"), ("brasil", "🇧🇷"),
    ("bom dia", "🌞"), ("boa noite", "🌙"), ("deus", "🙏"), ("god", "🙏"), ("amem", "🙏"), ("reza", "🙏"),
    ("pray", "🙏"), ("igreja", "⛪"), ("coach", "📈"), ("motiva", "💪"), ("forca", "💪"), ("strong", "💪"),
    ("academia", "🏋️"), ("gym", "🏋️"), ("cerebro", "🧠"), ("brain", "🧠"), ("genio", "🧠"), ("olho", "👀"),
    ("eye", "👀"), ("olha", "👀"), ("look", "👀"), ("tchau", "👋"), ("bye", "👋"), (" oi ", "👋"), ("hello", "👋"),
]


def palpite(nome):
    """Emoji pelo nome do arquivo, sem acento e sem diferença de maiúscula ('Avião' acha 'aviao')."""
    import unicodedata
    n = " " + unicodedata.normalize("NFKD", nome.lower()).encode("ascii", "ignore").decode() + " "
    n = re.sub(r"[^a-z0-9]+", " ", n)
    return next((e for k, e in PALPITE if k in n), "🔊")


def favoritos():
    if FAVS.exists():
        return set(json.loads(FAVS.read_text(encoding="utf-8")))
    # 1ª vez: começa com o que estiver numa pasta '1 favoritos' (se existir)
    ini = {f.relative_to(MIDIA).as_posix() for f in (MIDIA / "1 favoritos").glob("*") if f.is_file()}
    FAVS.write_text(json.dumps(sorted(ini), ensure_ascii=False, indent=1), encoding="utf-8")
    return ini


ROTULO = {"sons": "🔊 sons", "videos": "🎬 vídeos", "jogos": "🎮 sons de jogos", "caros": "💸 caros", "celular": "📱 do celular"}


def pasta_segura(nome):
    """Nome de aba/pasta sem barra, ponto no começo ou caractere proibido no Windows."""
    n = "".join(c for c in (nome or "").strip() if c not in '\\/:*?"<>|').strip(" .")
    return n[:40]


def botoes():
    abas = {d.name: [] for d in sorted(MIDIA.iterdir()) if d.is_dir()} if MIDIA.exists() else {}
    for f in sorted(MIDIA.rglob("*")):
        ext = f.suffix.lower()
        if not f.is_file() or ext not in SOM | VIDEO | IMAGEM:
            continue
        aba = f.parent.name if f.parent != MIDIA else "geral"
        tipo = "som" if ext in SOM else "video" if ext in VIDEO else "imagem"
        rel = f.relative_to(MIDIA).as_posix()
        abas.setdefault(aba, []).append({"id": rel, "nome": f.stem, "tipo": tipo, "pasta": aba,
                                         "url": "/midia/" + urllib.parse.quote(rel)})
    favs = favoritos()
    emojis = json.loads(EMOJIS.read_text(encoding="utf-8")) if EMOJIS.exists() else {}
    imgs = {f.stem.lower(): f for f in ICONES.glob("*") if f.suffix.lower() in IMAGEM} if ICONES.exists() else {}
    for bs in abas.values():
        for b in bs:
            b["fav"] = b["id"] in favs
            if b["nome"].lower() in imgs:
                b["icone"] = "/icones/" + urllib.parse.quote(imgs[b["nome"].lower()].name)
            if b["tipo"] == "som":
                b["emoji"] = emojis.get(b["id"]) or palpite(b["nome"])
    todos = [b for bs in abas.values() for b in bs]
    # nome e ordem das abas no painel (a pasta continua com o nome simples)
    rotulo = ROTULO
    ordem = list(rotulo) + sorted(a for a in abas if a not in rotulo)
    abas = {rotulo.get(a, a): abas[a] for a in ordem if a in abas}
    # aba FAVORITOS (as estrelas) primeiro: sons e depois vídeos (GIF/imagem junto dos vídeos); o painel põe os títulos
    favs_ = [b for b in todos if b["fav"]]
    return {"⭐ favoritos": [b for b in favs_ if b["tipo"] == "som"] + [b for b in favs_ if b["tipo"] != "som"], **abas}


def avisar(evento):
    with trava:
        for q in list(ouvintes):
            q.put(evento)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def enviar(self, corpo, tipo="text/html; charset=utf-8", cod=200):
        self.send_response(cod)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def enviar_arquivo(self, f, tipo):
        """Arquivo grande em pedaços, com Range (o <video> pede pedaços para tocar e repetir sem travar)."""
        tam = f.stat().st_size
        ini, fim = 0, tam - 1
        rng = self.headers.get("Range", "")
        if rng.startswith("bytes="):
            a, _, b = rng[6:].partition("-")
            ini = int(a) if a else max(0, tam - int(b))
            fim = int(b) if (a and b) else tam - 1
        self.send_response(206 if rng else 200)
        self.send_header("Content-Type", tipo)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(fim - ini + 1))
        if rng:
            self.send_header("Content-Range", f"bytes {ini}-{fim}/{tam}")
        self.end_headers()
        try:
            with open(f, "rb") as h:
                h.seek(ini); falta = fim - ini + 1
                while falta > 0:
                    bloco = h.read(min(1 << 20, falta))
                    if not bloco:
                        break
                    self.wfile.write(bloco); falta -= len(bloco)
        except (ConnectionError, OSError):
            pass

    def achar(self, fid):
        return next((b for bs in botoes().values() for b in bs if b["id"] == fid), None)

    @staticmethod
    def tirar_icone(nome):
        for f in (ICONES.glob("*") if ICONES.exists() else []):
            if f.stem.lower() == nome.lower() and f.suffix.lower() in IMAGEM:
                f.unlink()

    def do_POST(self):
        """Celular (ou PC) manda foto/som/vídeo: vira botão na aba 'celular' e, se tocar=1, aparece na hora."""
        p = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(p.query)
        if p.path == "/icone":                       # ✏️ imagem própria de um botão (vira dados/icones/<nome>.<ext>)
            b = self.achar(q.get("id", [""])[0])
            ext = Path(q.get("nome", [""])[0]).suffix.lower()
            n = int(self.headers.get("Content-Length", 0))
            if not b or ext not in IMAGEM or not 0 < n <= 20_000_000:
                return self.enviar(b"imagem invalida", cod=400)
            ICONES.mkdir(parents=True, exist_ok=True)
            self.tirar_icone(b["nome"])
            (ICONES / (b["nome"] + ext)).write_bytes(self.rfile.read(n))
            return self.enviar(b"ok", "text/plain")
        if p.path != "/enviar":
            return self.enviar(b"404", cod=404)
        nome = Path(q.get("nome", ["arquivo"])[0]).name
        n = int(self.headers.get("Content-Length", 0))
        if not nome or n <= 0 or n > 300_000_000 or Path(nome).suffix.lower() not in SOM | VIDEO | IMAGEM:
            return self.enviar(b"arquivo invalido", cod=400)
        aba = pasta_segura(q.get("aba", [""])[0])
        if not aba:                                  # sem aba (celular): vai para 'celular' com a hora no nome
            aba, nome = "celular", f"{time.strftime('%d-%m %H%M%S')} {nome}"
        pasta = MIDIA / aba
        pasta.mkdir(parents=True, exist_ok=True)
        destino = pasta / nome
        k = 2
        while destino.exists():                      # mesmo nome: não sobrescreve, numera
            destino = pasta / f"{Path(nome).stem} ({k}){Path(nome).suffix}"; k += 1
        with open(destino, "wb") as f:
            restam = n
            while restam > 0:
                bloco = self.rfile.read(min(1 << 20, restam))
                if not bloco:
                    break
                f.write(bloco); restam -= len(bloco)
        rel = destino.relative_to(MIDIA).as_posix()
        if q.get("tocar", ["0"])[0] == "1":
            b = next((b for bs in botoes().values() for b in bs if b["id"] == rel), None)
            if b:
                avisar({"acao": "tocar", "volume": 0.8, "t": time.time(), **b})
        return self.enviar(b"ok", "text/plain")

    def do_GET(self):
        p = urllib.parse.urlparse(self.path)
        if p.path == "/":
            return self.enviar((AQUI / "painel.html").read_bytes())
        if p.path == "/icone.png":
            return self.enviar((AQUI / "icone.png").read_bytes(), "image/png")
        if p.path == "/fundo-player":                # a fonte 'Fundo animado' do OBS
            return self.enviar((AQUI / "fundo_player.html").read_bytes())
        if p.path == "/overlay":
            return self.enviar((AQUI / "overlay.html").read_bytes())
        if p.path == "/abas":                         # rótulo da aba -> pasta (para o ➕ adicionar saber onde salvar)
            ds = sorted(d.name for d in MIDIA.iterdir() if d.is_dir()) if MIDIA.exists() else []
            return self.enviar(json.dumps({ROTULO.get(d, d): d for d in ds}, ensure_ascii=False).encode(), "application/json")
        if p.path == "/botoes":
            return self.enviar(json.dumps(botoes(), ensure_ascii=False).encode(), "application/json")
        if p.path in ("/tocar", "/parar", "/pausar", "/continuar"):
            q = urllib.parse.parse_qs(p.query)
            ev = {"acao": p.path[1:], "id": q.get("id", [""])[0], "t": time.time()}
            if ev["acao"] == "tocar":
                b = next((b for bs in botoes().values() for b in bs if b["id"] == ev["id"]), None)
                if not b:
                    return self.enviar(b"nao achei", cod=404)
                ev.update(b)
                ev["volume"] = float(q.get("v", ["0.8"])[0])
                ev["repetir"] = q.get("r", ["0"])[0] == "1"
                ev["quem"] = q.get("quem", [""])[0]          # nome de quem pagou (memes pagos)
            avisar(ev)
            return self.enviar(b"ok", "text/plain")
        if p.path == "/favorito":                     # estrela: liga/desliga um favorito
            q = urllib.parse.parse_qs(p.query)
            fid, on = q.get("id", [""])[0], q.get("on", ["1"])[0] == "1"
            with trava:
                favs = favoritos()
                (favs.add if on else favs.discard)(fid)
                FAVS.write_text(json.dumps(sorted(favs), ensure_ascii=False, indent=1), encoding="utf-8")
            return self.enviar(b"ok", "text/plain")
        if p.path == "/apagar":                       # 🗑 no botão: o arquivo vai para a LIXEIRA (dá para recuperar)
            fid = urllib.parse.parse_qs(p.query).get("id", [""])[0]
            f = (MIDIA / fid).resolve()
            if not fid or MIDIA.resolve() not in f.parents or not f.is_file():
                return self.enviar(b"nao achei", cod=404)
            cmd = ("Add-Type -AssemblyName Microsoft.VisualBasic; [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile("
                   "$env:ALVO, 'OnlyErrorDialogs', 'SendToRecycleBin')")
            r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], env={**__import__("os").environ, "ALVO": str(f)},
                               capture_output=True, creationflags=0x08000000)
            if f.exists():
                return self.enviar(("nao consegui: " + r.stderr.decode(errors="ignore")[:200]).encode(), cod=500)
            with trava:
                favs = favoritos()
                if fid in favs:
                    favs.discard(fid)
                    FAVS.write_text(json.dumps(sorted(favs), ensure_ascii=False, indent=1), encoding="utf-8")
                em = json.loads(EMOJIS.read_text(encoding="utf-8")) if EMOJIS.exists() else {}
                if em.pop(fid, None):
                    EMOJIS.write_text(json.dumps(em, ensure_ascii=False, indent=1), encoding="utf-8")
            return self.enviar(b"ok", "text/plain")
        if p.path == "/aba/criar":                    # ➕ nova aba = nova pasta em dados/midia
            nome = pasta_segura(urllib.parse.parse_qs(p.query).get("nome", [""])[0])
            if not nome:
                return self.enviar(b"nome invalido", cod=400)
            (MIDIA / nome).mkdir(parents=True, exist_ok=True)
            return self.enviar(b"ok", "text/plain")
        if p.path == "/editar":                       # ✏️ renomear o botão e/ou escolher o emoji
            q = urllib.parse.parse_qs(p.query)
            fid = q.get("id", [""])[0]
            b = self.achar(fid)
            if not b:
                return self.enviar(b"nao achei", cod=404)
            f = MIDIA / fid
            novo = pasta_segura(q.get("nome", [b["nome"]])[0]) or b["nome"]
            with trava:
                em = json.loads(EMOJIS.read_text(encoding="utf-8")) if EMOJIS.exists() else {}
                favs = favoritos()
                nid = fid
                if novo != b["nome"]:
                    alvo = f.with_name(novo + f.suffix)
                    if alvo.exists():
                        return self.enviar("já existe um botão com esse nome".encode(), cod=409)
                    f.rename(alvo)
                    nid = alvo.relative_to(MIDIA).as_posix()
                    for img in (ICONES.glob("*") if ICONES.exists() else []):   # a imagem própria acompanha o nome
                        if img.stem.lower() == b["nome"].lower() and img.suffix.lower() in IMAGEM:
                            img.rename(img.with_name(novo + img.suffix))
                    if fid in em:
                        em[nid] = em.pop(fid)
                    if fid in favs:
                        favs.discard(fid); favs.add(nid)
                        FAVS.write_text(json.dumps(sorted(favs), ensure_ascii=False, indent=1), encoding="utf-8")
                if "emoji" in q:
                    e = q["emoji"][0].strip()[:8]
                    if e:
                        em[nid] = e
                    else:
                        em.pop(nid, None)             # vazio = volta a adivinhar pelo nome
                EMOJIS.parent.mkdir(parents=True, exist_ok=True)
                EMOJIS.write_text(json.dumps(em, ensure_ascii=False, indent=1), encoding="utf-8")
            return self.enviar(b"ok", "text/plain")
        if p.path == "/icone/remover":                # ✏️ tira a imagem própria (volta o emoji)
            b = self.achar(urllib.parse.parse_qs(p.query).get("id", [""])[0])
            if b:
                self.tirar_icone(b["nome"])
            return self.enviar(b"ok", "text/plain")
        if p.path == "/volume":                    # o 'volume na live' do painel muda o que está tocando agora
            v = min(1.0, max(0.0, float(urllib.parse.parse_qs(p.query).get("v", ["0.8"])[0])))
            avisar({"acao": "volume", "volume": v, "t": time.time()})
            return self.enviar(b"ok", "text/plain")
        if p.path == "/iniciou":                      # o overlay avisa que um PAGO da fila começou (o painel mostra no ar)
            q = urllib.parse.parse_qs(p.query)
            b = next((b for bs in botoes().values() for b in bs if b["id"] == q.get("id", [""])[0]), None)
            if b:
                avisar({**b, "acao": "iniciou", "volume": 0.8, "quem": q.get("quem", [""])[0], "t": time.time()})
            return self.enviar(b"ok", "text/plain")
        if p.path.startswith("/pago/"):                       # liga/desliga os MEMES PAGOS (Super Chat)
            global PAGO
            acao, erro = p.path[6:], ""
            link = urllib.parse.parse_qs(p.query).get("url", [LINK_DA_LIVE])[0]
            if acao == "ligar" and not link:
                erro = "Falta o link da live: copie config.exemplo.json para config.json e ponha o seu em 'link_da_live'."
            elif acao == "ligar" and not (PAGO and PAGO.poll() is None):
                PAGO = subprocess.Popen([sys.executable, str(AQUI / "memes_pagos.py"), link],
                                        stdout=open(LOG_PAGOS, "a", encoding="utf-8"),
                                        stderr=subprocess.STDOUT, creationflags=0x08000000)
            elif acao == "desligar" and PAGO and PAGO.poll() is None:
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(PAGO.pid)], capture_output=True)   # leva o yt-dlp junto
            ligado = bool(PAGO and PAGO.poll() is None)
            pedidos = []
            arq = PEDIDOS
            if arq.exists():
                pedidos = arq.read_text(encoding="utf-8").splitlines()[-8:]
            card = json.loads(CARDAPIO.read_text(encoding="utf-8")) if CARDAPIO.exists() else []
            return self.enviar(json.dumps({"ligado": ligado, "pedidos": pedidos, "cardapio": card, "erro": erro}, ensure_ascii=False).encode(),
                               "application/json")
        if p.path == "/eventos":                     # o overlay escuta aqui (Server-Sent Events)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            q = queue.Queue()
            with trava:
                ouvintes.append(q)
            try:
                while True:
                    try:
                        ev = q.get(timeout=15)
                        self.wfile.write(f"data: {json.dumps(ev, ensure_ascii=False)}\n\n".encode())
                    except queue.Empty:
                        self.wfile.write(b": ping\n\n")
                    self.wfile.flush()
            except Exception:
                pass
            finally:
                with trava:
                    ouvintes.remove(q)
            return
        if p.path.startswith("/live/"):                      # 🎛️ botões da live (live.py): cenas, mic, gravar, replay...
            import live
            q = urllib.parse.parse_qs(p.query)
            acao = p.path[6:]
            try:
                if acao == "estado":
                    return self.enviar(json.dumps(live.estado(), ensure_ascii=False).encode(), "application/json")
                {"cena": lambda: live.cena(q.get("nome", [""])[0]), "mic": lambda: live.mic(q.get("mudo", ["1"])[0] == "1"),
                 "gravar": live.gravar, "replay": live.replay, "celular": live.celular, "musica": live.tecla_musica}[acao]()
                return self.enviar(b"ok", "text/plain")
            except KeyError:
                return self.enviar(b"404", cod=404)
            except Exception as ex:
                return self.enviar(str(ex).encode(), "text/plain", cod=500)
        if p.path.startswith("/fundo"):                      # 🌄 fundos animados da live (fundos.py)
            import fundos
            q = urllib.parse.parse_qs(p.query)
            try:
                if p.path == "/fundos":
                    return self.enviar(json.dumps(fundos.lista(leve="leve" in q), ensure_ascii=False).encode(), "application/json")
                if p.path.startswith("/fundos/video/"):
                    f = (fundos.FUNDOS / urllib.parse.unquote(p.path[14:])).resolve()
                    if fundos.FUNDOS.resolve() == f.parent and f.suffix == ".mp4" and f.is_file():
                        return self.enviar_arquivo(f, "video/mp4")
                    return self.enviar(b"404", cod=404)
                if p.path.startswith("/fundos/miniatura/"):
                    f = (fundos.MINI / urllib.parse.unquote(p.path[18:])).resolve()
                    if fundos.MINI.resolve() in f.parents and f.is_file():
                        return self.enviar(f.read_bytes(), "image/jpeg")
                    return self.enviar(b"404", cod=404)
                if p.path == "/fundo":
                    fundos.aplicar(q.get("arq", [""])[0])
                elif p.path == "/fundo/velocidade":
                    fundos.velocidade(q.get("v", ["100"])[0])
                elif p.path == "/fundo/mostrar":
                    fundos.mostrar(q.get("on", ["1"])[0] == "1")
                return self.enviar(b"ok", "text/plain")
            except Exception as ex:
                return self.enviar(str(ex).encode(), "text/plain", cod=500)
        if p.path.startswith("/icones/"):
            f = (ICONES / urllib.parse.unquote(p.path[8:])).resolve()
            if ICONES.resolve() in f.parents and f.is_file():
                return self.enviar(f.read_bytes(), mimetypes.guess_type(f.name)[0] or "application/octet-stream")
        if p.path.startswith("/midia/"):
            f = (MIDIA / urllib.parse.unquote(p.path[7:])).resolve()
            if MIDIA.resolve() in f.parents and f.is_file():
                return self.enviar(f.read_bytes(), mimetypes.guess_type(f.name)[0] or "application/octet-stream")
        self.enviar(b"404", cod=404)


if __name__ == "__main__":
    for pasta in ("sons", "videos", "caros", "celular"):
        (MIDIA / pasta).mkdir(parents=True, exist_ok=True)
    ICONES.mkdir(parents=True, exist_ok=True)
    print(f"Tieta Deck no ar: painel http://localhost:{PORTA}/  |  OBS (fonte Navegador): http://localhost:{PORTA}/overlay")
    sys.path.insert(0, str(AQUI))
    import fundos
    fundos.AVISAR = avisar          # a aba 🌄 manda trocar fundo/velocidade direto para o player do OBS
    fundos.iniciar_vigia()          # gera o fundo sozinho quando você solta um zip de parallax ou um vídeo na pasta
    # 0.0.0.0: o celular no mesmo Wi-Fi também abre
    ThreadingHTTPServer(("0.0.0.0", PORTA), H).serve_forever()
