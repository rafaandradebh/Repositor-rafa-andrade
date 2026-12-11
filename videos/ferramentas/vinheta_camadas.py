"""Separa a logo 'BH tem nada pá fazê' em camadas para animar.

Uso: python3 vinheta_camadas.py logo.png pasta_saida
Gera PNGs RGBA no mesmo tamanho da logo: placa, capivara, obelisco,
raios, respingo_esq, respingo_dir, sublinhado.
"""
import sys, os
import numpy as np
from PIL import Image
from scipy import ndimage

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
im = np.array(Image.open(src).convert("RGBA")).astype(np.int32)
H, W = im.shape[:2]
R, G, B, A = im[..., 0], im[..., 1], im[..., 2], im[..., 3]
alpha = A > 8
yy, xx = np.mgrid[0:H, 0:W]

# letras creme (BH TEM / PÁ): claras, quentes, pouco saturadas
cream = (R > 215) & (G > 175) & (B > 115) & ((R - B) > 35) & ((R - B) < 120)
# vermelho (respingos e sublinhado)
red = (R > 180) & (G < 90) & (B < 80) & ((R - B) > 120) & alpha


def topo_letras(x0, x1, ymin, ymax):
    """Para cada coluna, o primeiro pixel creme (topo das letras) abaixo de ymin."""
    top = np.full(W, ymax)
    for x in range(x0, x1):
        col = np.where(cream[ymin:ymax, x])[0]
        if len(col):
            top[x] = ymin + col[0]
    top = ndimage.median_filter(top, size=9)
    return top


# capivara: tudo acima do topo das letras, colunas 250-790
top = topo_letras(250, 790, 300, 420)
capi = alpha & (xx >= 250) & (xx < 790) & (yy < (top[None, :] - 6)) & (yy < 364)
# obelisco: acima do topo do M, colunas 920-1215 (raios saem separados)
# borda de baixo da base do obelisco (medida na logo)
lim = 330 + (xx - 990) * 0.165
lab, n = ndimage.label(alpha)
sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
raios = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if 1000 < s < 20000])
obel = alpha & ~raios & (xx >= 920) & (xx < 1215) & (yy < lim)


def grupo_vermelho(sel, dil=14):
    l, k = ndimage.label(red & sel)
    s = ndimage.sum(np.ones_like(l), l, range(1, k + 1))
    m = np.isin(l, [i + 1 for i, v in enumerate(s) if v > 800])
    m = ndimage.binary_fill_holes(m)
    return ndimage.binary_dilation(m, iterations=dil) & alpha & sel


resp_e = grupo_vermelho((xx < 352) & (yy > 540) & (yy < 820), dil=24)
resp_d = grupo_vermelho((xx > 1100) & (yy > 520) & (yy < 760), dil=24)
sub = grupo_vermelho(yy > 955, dil=24)

layers = {"capivara": capi, "obelisco": obel, "raios": raios,
          "respingo_esq": resp_e, "respingo_dir": resp_d, "sublinhado": sub}
usado = np.zeros_like(alpha)
for k, m in layers.items():
    m = m & ~usado
    usado |= m
    layers[k] = m
layers["placa"] = alpha & ~usado

base = np.array(Image.open(src).convert("RGBA"))
for k, m in layers.items():
    o = base.copy()
    o[..., 3] = np.where(m, o[..., 3], 0)
    Image.fromarray(o).save(os.path.join(out, k + ".png"))
    print(k, int(m.sum()))

# placa com "reboco": faixa marrom sob a capivara/obelisco (cobre o vão
# enquanto eles ainda não subiram) e pelos da capivara entre as letras
# pintados de marrom (versão do início, antes da capivara aparecer)
MARROM = np.array([52, 26, 12, 255], np.uint8)
placa = alpha & ~usado
perto = ndimage.binary_dilation(placa, iterations=22)
reboco = (layers["capivara"] | layers["obelisco"]) & perto
o = base.copy()
o[..., 3] = np.where(placa, o[..., 3], 0)
o[reboco] = MARROM
Image.fromarray(o).save(os.path.join(out, "placa.png"))
pelo = placa & (xx >= 250) & (xx < 790) & (yy < 440) & (R > 120) & ((R - G) > 40) & (B < 120) & ~cream
pelo = ndimage.binary_dilation(pelo, iterations=2) & placa & ~cream
o[pelo] = MARROM
Image.fromarray(o).save(os.path.join(out, "placa_inicio.png"))
