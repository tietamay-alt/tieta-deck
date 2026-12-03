"""Aba 🎛️ live do Tieta Deck: os botões de Stream Deck que importam na live, falando com o OBS (obs-websocket).
- cenas (a que está no ar acende), mic (muta todas as fontes de 'obs_mics' do config), gravar, salvar replay,
  📱 liga/desliga a fonte 'obs_celular' na cena no ar (opcional), ▶ música = tecla de mídia Play/Pause do Windows."""
import ctypes, time
import fundos
from config import OBS_MICS as MICS, OBS_CELULAR as CEL, OBS_CENAS_OCULTAS as OCULTAS


def _o(*pedidos):
    return fundos.obs(list(pedidos))


def _nomes_entradas():
    return {i["inputName"] for i in _o(("GetInputList", {}))[0]["inputs"]}


def estado():
    r = _o(("GetSceneList", {}), ("GetRecordStatus", {}), ("GetReplayBufferStatus", {}), ("GetCurrentProgramScene", {}))
    cenas = [s["sceneName"] for s in reversed(r[0]["scenes"]) if s["sceneName"] not in OCULTAS | {CEL}]
    atual = r[3]["sceneName"]
    ents = _nomes_entradas()
    mics = [m for m in MICS if m in ents]
    mudo = all(_o(("GetInputMute", {"inputName": m}))[0]["inputMuted"] for m in mics) if mics else False
    cel = False
    if CEL:
        for it in _o(("GetSceneItemList", {"sceneName": atual}))[0]["sceneItems"]:
            if it["sourceName"] == CEL:
                cel = it["sceneItemEnabled"]
    return {"cenas": cenas, "atual": atual, "mic_mudo": mudo, "gravando": r[1].get("outputActive", False),
            "replay": r[2].get("outputActive", False), "celular": cel}


def cena(nome):
    _o(("SetCurrentProgramScene", {"sceneName": nome}))


def mic(mudo):
    ents = _nomes_entradas()
    achou = [m for m in MICS if m in ents]
    if not achou:
        raise RuntimeError("não achei o mic no OBS: ponha o nome da fonte em 'obs_mics' no config.json")
    for m in achou:
        _o(("SetInputMute", {"inputName": m, "inputMuted": bool(mudo)}))


def gravar():
    _o(("ToggleRecord", {}))


def replay():
    st = _o(("GetReplayBufferStatus", {}))[0]
    if not st.get("outputActive"):
        _o(("StartReplayBuffer", {})); time.sleep(1.5)
        raise RuntimeError("o buffer de replay estava desligado: liguei agora; aperta de novo daqui a pouco para salvar")
    _o(("SaveReplayBuffer", {}))


def celular():
    if not CEL:
        raise RuntimeError("defina 'obs_celular' no config.json (o nome da fonte que esse botão liga e desliga)")
    atual = _o(("GetCurrentProgramScene", {}))[0]["sceneName"]
    for it in _o(("GetSceneItemList", {"sceneName": atual}))[0]["sceneItems"]:
        if it["sourceName"] == CEL:
            _o(("SetSceneItemEnabled", {"sceneName": atual, "sceneItemId": it["sceneItemId"], "sceneItemEnabled": not it["sceneItemEnabled"]}))
            return
    raise RuntimeError(f"essa cena não tem a fonte '{CEL}'")


def tecla_musica():
    """Tecla de mídia Play/Pause do Windows (Spotify, Reprodutor Multimídia, YouTube no navegador...)."""
    VK = 0xB3
    ctypes.windll.user32.keybd_event(VK, 0, 0, 0); ctypes.windll.user32.keybd_event(VK, 0, 2, 0)
