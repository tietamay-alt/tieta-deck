"""Fundos animados da live (aba 🌄 fundos do Tieta Deck).
- Cada .mp4 em dados/fundos vira um fundo (miniatura gerada sozinha; precisa do ffmpeg).
- No OBS: fonte 'Navegador' chamada 'Fundo animado' com http://localhost:8765/fundo-player (1920x1080).
  Clicar troca o fundo (esmaecendo); a barra muda a VELOCIDADE (10-200%) sem piscar; 'mostrar' liga/desliga a fonte.
- Soltou um .zip de camadas de parallax ou um vídeo .mp4/.webm/.mov em 'dados/fundos/SOLTE AQUI (zip ou mp4)':
  vira fundo sozinho (fundo_parallax.py / ffmpeg)."""
import base64, hashlib, json, os, shutil, subprocess, sys, threading, time
from pathlib import Path

from config import FUNDOS, OBS_PORTA, OBS_SENHA, OBS_FUNDO, NAO_GERAR_COM

PACOTES = FUNDOS / "SOLTE AQUI (zip ou mp4)"
MINI = FUNDOS / ".miniaturas"
ESTADO = FUNDOS / "estado.json"
GERADOR = Path(__file__).resolve().parent / "fundo_parallax.py"
FONTE = OBS_FUNDO
CFG = Path(os.environ["APPDATA"]) / "obs-studio/plugin_config/obs-websocket/config.json"
gerando = {"nome": "", "erro": ""}
AVISAR = None          # o servidor põe aqui a função que manda eventos para o overlay/player (SSE)
_trava = threading.Lock()


def estado():
    try:
        return json.loads(ESTADO.read_text(encoding="utf-8"))
    except Exception:
        return {"atual": "", "velocidade": 100, "visivel": True}


def salvar(e):
    ESTADO.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")


def obs(pedidos):
    """Manda uma lista de (tipo, dados) ao OBS e devolve as respostas. Sem OBS aberto: levanta erro."""
    import websocket
    senha = OBS_SENHA or (json.loads(CFG.read_text(encoding="utf-8-sig")).get("server_password", "") if CFG.exists() else "")
    ws = websocket.create_connection(f"ws://127.0.0.1:{OBS_PORTA}", timeout=5)
    try:
        hello = json.loads(ws.recv())["d"]; ident = {"rpcVersion": 1}
        a = hello.get("authentication")
        if a:
            s = base64.b64encode(hashlib.sha256((senha + a["salt"]).encode()).digest()).decode()
            ident["authentication"] = base64.b64encode(hashlib.sha256((s + a["challenge"]).encode()).digest()).decode()
        ws.send(json.dumps({"op": 1, "d": ident})); ws.recv()
        out = []
        for i, (t, d) in enumerate(pedidos):
            ws.send(json.dumps({"op": 6, "d": {"requestType": t, "requestId": str(i), "requestData": d}}))
            while True:
                m = json.loads(ws.recv())
                if m["op"] == 7 and m["d"]["requestId"] == str(i):
                    out.append(m["d"].get("responseData") or {}); break
        return out
    finally:
        ws.close()


def _nome_fonte():
    """A fonte do OBS (padrão 'Fundo animado'; se houver uma 'Fundo animado (...)', renomeia na primeira vez)."""
    nomes = [i["inputName"] for i in obs([("GetInputList", {})])[0]["inputs"]]
    if FONTE in nomes:
        return FONTE
    velho = next((n for n in nomes if n.startswith("Fundo animado")), None)
    if velho:
        obs([("SetInputName", {"inputName": velho, "newInputName": FONTE})])
        return FONTE
    raise RuntimeError(f"o OBS não tem a fonte '{FONTE}'")


def miniatura(mp4):
    MINI.mkdir(parents=True, exist_ok=True)
    m = MINI / (mp4.stem + ".jpg")
    if not m.exists() or m.stat().st_mtime < mp4.stat().st_mtime:
        try:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "5", "-i", str(mp4), "-frames:v", "1", "-vf", "scale=320:-1",
                            str(m)], creationflags=0x08000000)
        except FileNotFoundError:
            pass                    # sem ffmpeg: o card aparece sem miniatura
    return m


def lista(leve=False):
    FUNDOS.mkdir(parents=True, exist_ok=True); PACOTES.mkdir(parents=True, exist_ok=True)
    e = estado()
    itens = [{"arq": f.name, "nome": f.stem.replace(" (loop 60s)", ""), "mini": "/fundos/miniatura/" + f.stem + ".jpg"}
             for f in sorted(FUNDOS.glob("*.mp4"))]
    if not leve:
        for f in FUNDOS.glob("*.mp4"):
            miniatura(f)
    esperando = [z.name for z in PACOTES.iterdir() if z.suffix.lower() in (".zip", ".mp4", ".webm", ".mov")]
    return {"itens": itens, "atual": e.get("atual", ""), "velocidade": e.get("velocidade", 100),
            "visivel": e.get("visivel", True), "gerando": gerando["nome"], "erro": gerando["erro"], "esperando": esperando,
            "pasta": str(PACOTES)}


def aplicar(arq):
    """Troca o fundo: o player (fundo_player.html, fonte 'Fundo animado' do OBS) esmaece de um para o outro."""
    f = FUNDOS / Path(arq).name
    if not f.is_file():
        raise RuntimeError("fundo não encontrado")
    e = estado(); e["atual"] = f.name; salvar(e)
    if AVISAR:
        AVISAR({"acao": "fundo", "arq": f.name, "velocidade": e.get("velocidade", 100), "t": time.time()})


def velocidade(v):
    """Muda a velocidade NA HORA, sem recarregar o vídeo (o player só troca o playbackRate): sem piscar."""
    v = max(10, min(200, int(v)))
    e = estado(); e["velocidade"] = v; salvar(e)
    if AVISAR:
        AVISAR({"acao": "fundo", "velocidade": v, "t": time.time()})


def mostrar(on):
    fonte = _nome_fonte()
    cenas = obs([("GetSceneList", {})])[0]["scenes"]
    for c in cenas:
        itens = obs([("GetSceneItemList", {"sceneName": c["sceneName"]})])[0]["sceneItems"]
        for it in itens:
            if it["sourceName"] == fonte:
                obs([("SetSceneItemEnabled", {"sceneName": c["sceneName"], "sceneItemId": it["sceneItemId"], "sceneItemEnabled": bool(on)})])
    e = estado(); e["visivel"] = bool(on); salvar(e)


def _pesado_aberto():
    """Algum programa da lista 'nao_gerar_fundo_com' aberto? (gerar fundo pesa; espera ele fechar)"""
    if not NAO_GERAR_COM:
        return False
    r = subprocess.run(["tasklist"], capture_output=True, text=True, errors="ignore", creationflags=0x08000000)
    return any(p.lower() in r.stdout.lower() for p in NAO_GERAR_COM)


def _vigia():
    while True:
        try:
            PACOTES.mkdir(parents=True, exist_ok=True)
            for z in sorted(f for f in PACOTES.iterdir() if f.suffix.lower() in (".zip", ".mp4", ".webm", ".mov")):
                if _pesado_aberto():
                    break
                with _trava:
                    gerando.update(nome=z.stem, erro="")
                    if z.suffix.lower() == ".zip":
                        cmd = [sys.executable.replace("pythonw", "python"), str(GERADOR), str(z), z.stem]
                    else:   # vídeo pronto: 1080p 30 quadros, sem som, mesmo loop
                        nome = z.stem.replace("-moewalls-com", "").replace("-", " ")
                        cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(z), "-an", "-vf",
                               "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30,format=yuv420p",
                               "-c:v", "libx264", "-crf", "21", "-preset", "slow", "-g", "60", "-movflags", "+faststart",
                               "-f", "mp4", str(FUNDOS / f"{nome}.mp4.part")]
                    r = subprocess.run(cmd, capture_output=True, text=True, creationflags=0x08000000)
                    parcial = FUNDOS / (z.stem.replace("-moewalls-com", "").replace("-", " ") + ".mp4.part")
                    if r.returncode == 0 and parcial.exists():
                        parcial.replace(parcial.with_suffix(""))          # só vira card quando terminou
                    if r.returncode == 0:
                        (PACOTES / "feitos").mkdir(exist_ok=True)
                        shutil.move(str(z), str(PACOTES / "feitos" / z.name))
                        gerando["erro"] = ""
                    else:
                        gerando["erro"] = f"{z.name}: {r.stderr.strip()[-200:]}"
                        (PACOTES / "com erro").mkdir(exist_ok=True)
                        shutil.move(str(z), str(PACOTES / "com erro" / z.name))
                    gerando["nome"] = ""
        except Exception as ex:
            gerando["erro"] = str(ex)
        time.sleep(10)


def iniciar_vigia():
    threading.Thread(target=_vigia, daemon=True).start()
