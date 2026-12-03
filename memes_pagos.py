"""MEMES PAGOS: lê o chat da live do YouTube e, quando chega um SUPER CHAT (ou Super Sticker) com o código
de um meme do cardápio e valor >= o preço, manda o deck tocar na live com o nome de quem pagou.

  python memes_pagos.py [link da live]        (padrão: 'link_da_live' do config.json)
  python memes_pagos.py cardapio              (refaz dados/cardapio.json a partir das abas do deck)

O chat vem do yt-dlp (grava o chat ao vivo num arquivo, que este programa vai lendo). Cada pedido fica anotado em
dados/pedidos_pagos.txt. Cardápio padrão: vídeos R$ 5,00; sons R$ 2,50; aba 'caros' (espalhafatosos) R$ 10,00
(mude em 'precos' no config.json). Quem pagou pede o meme escrevendo !codigo na mensagem do Super Chat.
Um pago por vez: o overlay põe os outros na FILA; END corta o atual e passa para o próximo.
"""
import json, re, subprocess, sys, time, unicodedata, urllib.parse, urllib.request
from datetime import datetime
from pathlib import Path

from config import MIDIA, CHAT, PEDIDOS, CARDAPIO, FAVS, PORTA, LINK_DA_LIVE, PRECOS

AQUI = Path(__file__).parent
YTDLP = [sys.executable.replace("pythonw", "python"), "-m", "yt_dlp"]
ABAS = ("videos", "caros")   # o que entra sozinho no cardápio (os sons que já estão nele ficam, mesmo em outra pasta)
PRECO_CARO = PRECOS["caros"]                # aba "caros": os espalhafatosos, que podem estragar a live
PRECO = {k: PRECOS[k] for k in ("video", "imagem", "som")}


def codigo(nome, usados):
    s = unicodedata.normalize("NFKD", nome.lower()).encode("ascii", "ignore").decode()
    s = re.sub(r"\(.*?\)", "", s)
    palavras = [p for p in re.findall(r"[a-z0-9]+", s) if p not in ("o", "a", "e", "de", "do", "da", "no", "na", "meme")]
    c = "".join(palavras[:2])[:14] or "meme"
    base, n = c, 2
    while c in usados:
        c, n = f"{base}{n}", n + 1
    usados.add(c)
    return c


def fazer_cardapio():
    antigo = {}
    if CARDAPIO.exists():
        antigo = {i["id"]: i for i in json.loads(CARDAPIO.read_text(encoding="utf-8"))}
    usados, itens = {i["codigo"] for i in antigo.values()}, []
    vistos = set()
    for aba in ABAS:
        for f in sorted((MIDIA / aba).glob("*")):
            ext = f.suffix.lower()
            tipo = "som" if ext in (".mp3", ".wav", ".ogg", ".m4a") else "video" if ext in (".mp4", ".webm", ".mov") else \
                   "imagem" if ext in (".gif", ".png", ".jpg", ".jpeg", ".webp") else None
            if not tipo:
                continue
            rid = f.relative_to(MIDIA).as_posix()
            if rid in antigo:                       # código e preço que já existiam não mudam
                itens.append(antigo[rid]); vistos.add(rid); continue
            itens.append({"id": rid, "nome": f.stem, "tipo": tipo, "codigo": codigo(f.stem, usados), "preco": PRECO_CARO if aba == "caros" else PRECO[tipo]})
    # sons com ESTRELA no painel entram no cardápio (R$ 2,50)
    favp = FAVS
    for rid in (json.loads(favp.read_text(encoding="utf-8")) if favp.exists() else []):
        f = MIDIA / rid
        if f.suffix.lower() in (".mp3", ".wav", ".ogg", ".m4a") and f.is_file() and rid not in vistos and rid not in antigo:
            itens.append({"id": rid, "nome": f.stem, "tipo": "som", "codigo": codigo(f.stem, usados), "preco": PRECO["som"]})
            vistos.add(rid)
    # os que já estavam no cardápio e vivem em outra aba continuam
    itens += [i for rid, i in antigo.items() if rid not in vistos and rid not in {x["id"] for x in itens}
              and (MIDIA / rid).is_file()]
    CARDAPIO.write_text(json.dumps(itens, ensure_ascii=False, indent=1), encoding="utf-8")
    return itens


def valor(txt):
    """'R$ 5,00' -> (5.0, 'BRL'); '$2.00' -> (2.0, 'outra')"""
    moeda = "BRL" if "R$" in txt else "outra"
    n = re.sub(r"[^\d,\.]", "", txt)
    if "," in n:
        n = n.replace(".", "").replace(",", ".")
    try:
        return float(n), moeda
    except ValueError:
        return 0.0, moeda


def pagos(linha):
    """Do formato do chat do yt-dlp: [(nome, valor_txt, mensagem)] dos Super Chats/Stickers."""
    out = []
    try:
        j = json.loads(linha)
    except Exception:
        return out
    if not isinstance(j, dict):
        return out
    acoes = j.get("replayChatItemAction", {}).get("actions", []) or j.get("actions", [])
    for a in acoes:
        it = a.get("addChatItemAction", {}).get("item", {})
        r = it.get("liveChatPaidMessageRenderer") or it.get("liveChatPaidStickerRenderer")
        if not r:
            continue
        nome = r.get("authorName", {}).get("simpleText", "alguém")
        val = r.get("purchaseAmountText", {}).get("simpleText", "")
        msg = "".join(x.get("text", "") for x in r.get("message", {}).get("runs", []))
        out.append((nome, val, msg))
    return out


def pedir(item, nome, val):
    q = urllib.parse.urlencode({"id": item["id"], "v": "0.8", "quem": nome})
    urllib.request.urlopen(f"http://127.0.0.1:{PORTA}/tocar?{q}", timeout=5).read()
    with open(PEDIDOS, "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}\t{nome}\t{val}\t!{item['codigo']}\n")
    print("PAGO:", nome, val, item["codigo"], flush=True)


def ouvir(link):
    itens = fazer_cardapio()
    por_codigo = {i["codigo"]: i for i in itens}
    pasta = CHAT / datetime.now().strftime("%Y-%m-%d %H-%M-%S")   # uma pasta por sessão (o arquivo velho pode estar preso)
    pasta.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen([*YTDLP, "--no-update", "--no-warnings", "--skip-download", "--write-subs",
                             "--sub-langs", "live_chat", "-o", str(pasta / "live.%(ext)s"), link],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000)
    lidos = {}
    print("ouvindo o chat de", link, flush=True)
    while proc.poll() is None:
        for arq in sorted(pasta.glob("live.live_chat.json*")):
            pos = lidos.get(arq.name, 0)
            try:
                with open(arq, "r", encoding="utf-8", errors="ignore") as f:
                    f.seek(pos)
                    bloco = f.read()
                    # só linhas inteiras: a última pode estar pela metade
                    corte = bloco.rfind("\n") + 1
                    lidos[arq.name] = pos + len(bloco[:corte].encode("utf-8", errors="ignore"))
            except OSError:
                continue
            for linha in bloco[:corte].splitlines():
                for nome, val, msg in pagos(linha):
                    v, moeda = valor(val)
                    cods = re.findall(r"!\s*([a-z0-9]+)", unicodedata.normalize("NFKD", msg.lower()).encode("ascii", "ignore").decode())
                    item = next((por_codigo[c] for c in cods if c in por_codigo), None)
                    if item and (moeda != "BRL" or v + 0.001 >= item["preco"]):
                        pedir(item, nome, val)
                    else:
                        with open(PEDIDOS, "a", encoding="utf-8") as f:
                            f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}\t{nome}\t{val}\t(sem meme) {msg[:80]}\n")
        time.sleep(1)
    print("o chat acabou (live encerrada?)", flush=True)


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else LINK_DA_LIVE
    if not arg:
        sys.exit("falta o link da live: ponha 'link_da_live' no config.json ou passe o link")
    if arg == "cardapio":
        for i in fazer_cardapio():
            print(f"!{i['codigo']:<16} R$ {i['preco']:.2f}  {i['nome']}")
    else:
        ouvir(arg)
