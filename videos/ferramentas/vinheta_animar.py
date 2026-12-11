"""Anima a logo 'BH tem nada pá fazê' (3 s, 30 fps, fundo transparente).

Uso: python3 vinheta_animar.py pasta_camadas pasta_frames [largura altura largura_logo]
Gera PNGs RGBA numerados (f_000.png ...). Depois o ffmpeg vira .mov/.webm.
"""
import sys, os, math
import numpy as np
from PIL import Image
from scipy import ndimage

cam, out = sys.argv[1], sys.argv[2]
OW, OH, LW = (int(v) for v in (sys.argv[3:6] or (1080, 1920, 980)))
FPS, DUR = 30, 3.0
os.makedirs(out, exist_ok=True)

names = ["placa", "placa_inicio", "capivara", "obelisco", "raios", "respingo_esq", "respingo_dir", "sublinhado"]
L = {k: Image.open(os.path.join(cam, k + ".png")).convert("RGBA") for k in names}
W, H = L["placa"].size
S = LW / W                      # escala global
CX, CY = 725, 545               # centro da logo
OCX, OCY = OW / 2, OH / 2


# ---------- easings ----------
def clamp(x): return max(0.0, min(1.0, x))
def prog(t, a, b): return clamp((t - a) / (b - a))
def out_back(x, s=1.9): x -= 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def out_elastic(x):
    if x in (0, 1): return x
    return 2 ** (-10 * x) * math.sin((x * 10 - 0.75) * (2 * math.pi) / 3) + 1
def in_back(x, s=2.2): return (s + 1) * x ** 3 - s * x ** 2
def out_cubic(x): return 1 - (1 - x) ** 3


# ---------- transformações ----------
def M_global():
    return np.array([[S, 0, OCX - S * CX], [0, S, OCY - S * CY], [0, 0, 1]])

def M_local(px, py, sx=1, sy=None, rot=0, dx=0, dy=0):
    """Escala/rotação em torno de (px,py) + deslocamento, em coords da logo."""
    sy = sx if sy is None else sy
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    T1 = np.array([[1, 0, -px], [0, 1, -py], [0, 0, 1]])
    SR = np.array([[c * sx, -s * sy, 0], [s * sx, c * sy, 0], [0, 0, 1]])
    T2 = np.array([[1, 0, px + dx], [0, 1, py + dy], [0, 0, 1]])
    return T2 @ SR @ T1

def render(img, M):
    if abs(np.linalg.det(M[:2, :2])) < 1e-6:
        return None
    inv = np.linalg.inv(M)
    pm = img.convert("RGBa")
    r = pm.transform((OW, OH), Image.AFFINE, tuple(inv[:2].flatten()), resample=Image.BICUBIC)
    return r.convert("RGBA")

def mask_of(img, M, grow=0):
    a = np.array(img)[..., 3] > 0
    if grow:
        a = ndimage.binary_dilation(a, iterations=grow)
    a = ndimage.binary_closing(a, iterations=4) if grow else a
    m = Image.fromarray((a * 255).astype(np.uint8))
    inv = np.linalg.inv(M)
    return np.array(m.transform((OW, OH), Image.AFFINE, tuple(inv[:2].flatten()), resample=Image.BILINEAR)) / 255.0

def apply_clip(im, clip):
    a = np.array(im).astype(np.float32)
    a[..., 3] *= clip
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))

G = M_global()
# máscaras fixas: capivara e obelisco "brotam" de trás das letras
clip_capi = mask_of(L["capivara"], G, grow=3)
clip_obel = mask_of(L["obelisco"], G, grow=3)

# brilho (shine): realce só nas letras claras/coloridas da placa
pa = np.array(L["placa"]).astype(np.float32)
lum = (0.3 * pa[..., 0] + 0.59 * pa[..., 1] + 0.11 * pa[..., 2]) / 255
shine_w = np.clip((lum - 0.35) / 0.4, 0, 1) * (pa[..., 3] / 255)
yy, xx = np.mgrid[0:H, 0:W]

# raios: cada um gira/pulsa em torno do próprio centro
rl, rn = ndimage.label(np.array(L["raios"])[..., 3] > 0)
rays = []
for i in range(1, rn + 1):
    m = rl == i
    if m.sum() < 500: continue
    cy, cx = ndimage.center_of_mass(m)
    a = np.array(L["raios"]).copy(); a[..., 3] = np.where(m, a[..., 3], 0)
    rays.append((Image.fromarray(a), cx, cy))

OBX, OBY = 1095, 330            # base do obelisco (origem dos raios)


def frame(t):
    canvas = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    layers = []

    # saída: 2.62 -> 3.0 s (respira e encolhe)
    ex = prog(t, 2.62, 3.0)
    gs = 1 + 0.06 * math.sin(math.pi * min(1, ex / 0.35)) if ex < 0.35 else (1.06 * (1 - in_back((ex - 0.35) / 0.65, 1.6)))
    gs = max(gs, 0.0)
    GE = G @ M_local(CX, CY, gs) if ex > 0 else G
    if gs <= 0.01:
        return canvas

    # respira de leve enquanto parado
    br = 1 + 0.012 * math.sin(2 * math.pi * (t - 1.2) / 1.2) * prog(t, 1.2, 1.5)

    # respingos (atrás da placa)
    for k, (px, py), t0 in (("respingo_esq", (350, 680), 0.28), ("respingo_dir", (1105, 650), 0.34)):
        p = prog(t, t0, t0 + 0.42)
        if p > 0:
            sc = out_back(p, 2.6)
            wob = 1 + 0.05 * math.sin(2 * math.pi * (t - t0) * 2.2) * prog(t, t0 + 0.4, t0 + 0.6)
            layers.append((L[k], GE @ M_local(px, py, sc * wob, rot=(1 - p) * (-25 if px < 700 else 25)), None))

    # placa: pop elástico
    p = prog(t, 0.0, 0.62)
    if p > 0:
        sc = out_elastic(p) * br
        sq = 1 + 0.10 * math.sin(math.pi * min(1, p * 2.2)) * (1 - p)   # squash & stretch
        cp = prog(t, 0.75, 1.0)
        img = L["placa"] if cp >= 1 else (L["placa_inicio"] if cp <= 0 else Image.blend(L["placa_inicio"], L["placa"], cp))
        sh = prog(t, 1.35, 1.85)
        if 0 < sh < 1:                    # faixa de brilho diagonal
            pos = -300 + sh * (W + 900)
            d = (xx + (yy - 545) * 0.55) - pos
            band = np.exp(-(d / 55.0) ** 2) * shine_w * 0.75
            a = pa.copy()
            a[..., :3] = a[..., :3] + (255 - a[..., :3]) * band[..., None]
            img = Image.fromarray(a.astype(np.uint8))
        layers.append((img, GE @ M_local(CX, 640, sc * sq, sc / sq, rot=(1 - out_cubic(p)) * -9), None))

    # sublinhado: risca da esquerda p/ direita
    p = prog(t, 0.42, 0.80)
    if p > 0:
        e = out_cubic(p)
        a = np.array(L["sublinhado"]).astype(np.float32)
        edge = 380 + e * 760
        a[..., 3] *= np.clip((edge - xx) / 40.0, 0, 1)
        layers.append((Image.fromarray(a.astype(np.uint8)), GE @ M_local(730, 1030, br, 1 + 0.25 * (1 - e)), None))

    # capivara: sobe de trás das letras e depois balança a cabeça
    p = prog(t, 0.55, 1.10)
    if p > 0:
        dy = (1 - out_back(p, 1.7)) * 330
        nod = prog(t, 1.75, 2.55)
        rot = 5.5 * math.sin(nod * 3 * math.pi) * (1 - nod) if 0 < nod < 1 else 0
        hop = -14 * math.sin(nod * math.pi * 2) * (1 - nod) if 0 < nod < 1 else 0
        layers.append((L["capivara"], GE @ M_local(525, 345, 1, rot=rot, dy=dy + hop), "capi"))

    # obelisco: sobe com um tranco
    p = prog(t, 0.78, 1.20)
    if p > 0:
        dy = (1 - out_back(p, 2.0)) * 300
        layers.append((L["obelisco"], GE @ M_local(1095, 330, 1, rot=(1 - p) * 6, dy=dy), "obel"))

    # raios: estouram e piscam
    for j, (img, cx, cy) in enumerate(rays):
        t0 = 1.12 + 0.05 * j
        p = prog(t, t0, t0 + 0.28)
        if p > 0:
            sc = out_back(p, 3.0) * (1 + 0.12 * math.sin(2 * math.pi * (t - t0) * 2.5) * prog(t, t0 + 0.3, t0 + 0.5))
            dx, dy = (cx - OBX) * (1 - p) * -0.6, (cy - OBY) * (1 - p) * -0.6
            layers.append((img, GE @ M_local(cx, cy, sc, dx=dx, dy=dy), None))

    for img, M, clip in layers:
        r = render(img, M)
        if r is None: continue
        if clip == "capi": r = apply_clip(r, clip_capi if ex == 0 else mask_of(L["capivara"], GE, 3))
        if clip == "obel": r = apply_clip(r, clip_obel if ex == 0 else mask_of(L["obelisco"], GE, 3))
        canvas.alpha_composite(r)
    return canvas


n = int(FPS * DUR)
only = os.environ.get("FRAMES")
idx = [int(v) for v in only.split(",")] if only else range(n)
for i in idx:
    frame(i / FPS).save(os.path.join(out, f"f_{i:03d}.png"))
print("ok", len(list(idx)))
