"""Fundo animado de live a partir de um pacote de camadas de parallax (itch.io / OpenGameArt): as camadas andam em
velocidades diferentes (a de trás quase parada, a da frente mais rápida) e vira um vídeo em loop SEM EMENDA, devagar
(fundo rápido demais deixa tonto).
uso: python fundo_parallax.py <pasta das camadas ou .zip> [nome] [segundos=60]
As camadas vão da de TRÁS para a da FRENTE pela ordem do nome (se o pacote numerar ao contrário, use --inverter).
Saída: dados/fundos/<nome> (loop Ns).mp4  -> aparece sozinho na aba 🌄 fundos do deck."""
import math, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

from config import FUNDOS as SAIDA   # dados/fundos (o deck mostra os fundos dali)


def medir(f):
    w, h = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
                           "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout.strip().split(",")[:2]
    return int(w), int(h)


PALAVRAS = [("sky", 0), ("ceu", 0), ("bg", 0), ("background", 0), ("back", 0), ("far", 1), ("distant", 1),
            ("cloud", 1.5), ("nuvem", 1.5), ("mountain", 2), ("muntain", 2), ("montanha", 2), ("hill", 2.5),
            ("tree", 3.5), ("building", 3), ("city", 3), ("mid", 3), ("near", 4), ("fore", 5), ("front", 5),
            ("ground", 5), ("grass", 5)]


def ordem(camadas):
    """De TRÁS para a FRENTE. 1) palavras do nome (sky/bg = trás, far, cloud, mountain, building, fore/front = frente;
    a mais específica vence: 'BackgroundMountain' é montanha); 2) sem palavra: a camada quase toda opaca é o céu (trás),
    e as outras pela altura do desenho (mais alto na imagem = mais longe)."""
    from PIL import Image
    import numpy as np

    def nota(c):
        n = c.stem.lower().replace("_", "").replace("-", "").replace("background", "bg").replace("foreground", "fore")
        achou = [v for k, v in PALAVRAS if k in n]
        a = np.array(Image.open(c).convert("RGBA"))[:, :, 3] > 10
        opaco = a.mean()
        ys = np.nonzero(a.any(axis=1))[0]
        centro = (ys.mean() / a.shape[0]) if len(ys) else 1
        if any(k in n for k in ("far", "distant", "longe")):
            base = 1                                  # 'far-buildings' fica atrás dos 'buildings'
        elif achou:
            base = max(achou)
        elif opaco > 0.95:
            base = 0
        else:
            base = 1 + 4 * centro
        # numeração de pacote que conta a partir da frente (ansimuz: 0000_foreground) já cai pelas palavras
        return (base, centro)
    return sorted(camadas, key=nota)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    origem = Path(args[0]); nome = args[1] if len(args) > 1 else origem.stem; seg = int(args[2]) if len(args) > 2 else 60
    tmp = None
    if origem.suffix.lower() == ".zip":
        tmp = Path(tempfile.mkdtemp()); zipfile.ZipFile(origem).extractall(tmp); origem = tmp
    camadas = sorted(p for p in origem.rglob("*.png") if "__MACOSX" not in p.parts)
    if not camadas:
        sys.exit("nenhuma camada .png")
    camadas = ordem(camadas)
    if "--inverter" in sys.argv:
        camadas = camadas[::-1]
    alt = max(medir(c)[1] for c in camadas)
    k = math.ceil(1080 / alt)                       # ampliação inteira (pixel art sem borrar)
    H = alt * k
    ent, filt = [], []
    for i, c in enumerate(camadas):
        ent += ["-loop", "1", "-i", str(c)]
    w0, h0 = medir(camadas[0])
    W0 = max(1920, w0 * k)
    filt.append(f"[0]scale={w0*k}:{h0*k}:flags=neighbor,scale={W0}:{H}:flags=neighbor,format=rgba[c0]")
    atual = "c0"
    n = len(camadas)
    for i in range(1, n):
        w, h = medir(camadas[i]); W = w * k
        reps = math.ceil((1920 + W) / W) + 1
        voltas = 1 + round(2 * (i - 1) / max(1, n - 2))   # de 1 volta (a de trás) a 3 voltas (a da frente) no loop: calmo
        vel = W * voltas / seg
        filt.append(f"[{i}]scale={W}:{h*k}:flags=neighbor,format=rgba,split={reps}" + "".join(f"[t{i}_{r}]" for r in range(reps))
                    + ";" + "".join(f"[t{i}_{r}]" for r in range(reps)) + f"hstack={reps}[l{i}]")
        filt.append(f"[{atual}][l{i}]overlay=x='-mod(t*{vel:.4f}\\,{W})':y=H-h[s{i}]")
        atual = f"s{i}"
    filt.append(f"[{atual}]crop=1920:1080:0:{H-1080},fps=30,format=yuv420p[v]")
    SAIDA.mkdir(parents=True, exist_ok=True)
    out = SAIDA / f"{nome} (loop {seg}s).mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ent, "-filter_complex", ";".join(filt), "-map", "[v]", "-t", str(seg),
                    "-c:v", "libx264", "-crf", "20", "-preset", "slow", "-g", "60", "-movflags", "+faststart", str(out)], check=True)
    if tmp:
        shutil.rmtree(tmp, ignore_errors=True)
    print("pronto:", out, f"({n} camadas, ampliação {k}x)")


if __name__ == "__main__":
    main()
