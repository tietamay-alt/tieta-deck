"""Configuração do Tieta Deck. Tudo tem um padrão que funciona sem mexer em nada.
Para mudar, copie 'config.exemplo.json' para 'config.json' e edite (o config.json não vai para o GitHub)."""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
try:
    _cfg = json.loads((RAIZ / "config.json").read_text(encoding="utf-8-sig"))
except FileNotFoundError:
    _cfg = {}

PORTA = int(_cfg.get("porta", 8765))
DADOS = Path(_cfg.get("pasta_dados") or RAIZ / "dados")          # seus sons, vídeos, estrelas e fundos ficam aqui
MIDIA = DADOS / "midia"            # cada pasta aqui dentro vira uma aba; cada arquivo vira um botão
ICONES = DADOS / "icones"          # imagem própria de um botão: mesmo nome do arquivo do som (.png/.jpg/.gif/.webp)
EMOJIS = DADOS / "icones.json"     # emoji de cada som (o painel adivinha pelo nome quando não tem)
FAVS = DADOS / "favoritos.json"
CARDAPIO = DADOS / "cardapio.json"
PEDIDOS = DADOS / "pedidos_pagos.txt"
CHAT = DADOS / "chat"
FUNDOS = DADOS / "fundos"
LOG_PAGOS = DADOS / "memes_pagos.log"

LINK_DA_LIVE = _cfg.get("link_da_live", "")     # ex.: https://www.youtube.com/@SEU_CANAL/live (memes pagos)
PRECOS = {"video": 5.00, "imagem": 2.50, "som": 2.50, "caros": 10.00, **_cfg.get("precos", {})}

# nomes das fontes no SEU OBS (aba 🎛️ live e 🌄 fundos)
OBS_PORTA = int(_cfg.get("obs_porta", 4455))
OBS_SENHA = _cfg.get("obs_senha", "")           # vazio = lê sozinho a senha do obs-websocket do próprio OBS
OBS_MICS = _cfg.get("obs_mics", ["Mic/Aux", "Captura de entrada de áudio"])
OBS_FUNDO = _cfg.get("obs_fundo", "Fundo animado")
OBS_CELULAR = _cfg.get("obs_celular", "")      # fonte/grupo que o botão 📱 liga e desliga (opcional)
OBS_CENAS_OCULTAS = set(_cfg.get("obs_cenas_ocultas", []))
# programas que, abertos, fazem o deck esperar para gerar fundos (ex.: um jogo competitivo pesado)
NAO_GERAR_COM = _cfg.get("nao_gerar_fundo_com", ["League of Legends.exe"])
