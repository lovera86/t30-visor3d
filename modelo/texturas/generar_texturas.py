# -*- coding: utf-8 -*-
# Genera las texturas de imagen (tileables) del T50 en T50_custom/texturas.
# Convenios: *_color.jpg (sRGB), *_normal.jpg (OpenGL, +Y arriba), *_orm.jpg (R=oclusión, G=rugosidad, B=metal).
import os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'texturas')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(50)
FONT = 'C:/Windows/Fonts/arialbd.ttf'

def save(arr, name, q=90):
    a = np.clip(arr, 0, 1)
    img = Image.fromarray((a * 255 + 0.5).astype(np.uint8))
    img.save(os.path.join(OUT, name), quality=q, subsampling=0) if name.endswith('.jpg') else img.save(os.path.join(OUT, name))

def tile_noise(n, scale, seed):
    """Ruido suave y tileable: suma de octavas por FFT con espectro 1/f^k."""
    r = np.random.default_rng(seed)
    f = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.fftfreq(n)[None, :] ** 2
    f[0, 0] = 1
    spec = (r.normal(size=(n, n)) + 1j * r.normal(size=(n, n))) / (f ** (scale / 2))
    spec[0, 0] = 0
    x = np.real(np.fft.ifft2(spec))
    x = (x - x.mean()) / (x.std() + 1e-9)
    return x

def blur_tile(x, sx, sy):
    """Desenfoque gaussiano tileable (anisótropo) por FFT."""
    n0, n1 = x.shape
    fy = np.fft.fftfreq(n0)[:, None]; fx = np.fft.fftfreq(n1)[None, :]
    g = np.exp(-2 * (np.pi ** 2) * ((fy * sy) ** 2 + (fx * sx) ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(x) * g))

def normal_from_height(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    nx, ny, nz = -dx * strength, dy * strength, np.ones_like(h)   # +Y arriba (OpenGL); filas crecen hacia abajo
    l = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    return np.stack([nx / l * 0.5 + 0.5, ny / l * 0.5 + 0.5, nz / l * 0.5 + 0.5], -1)

def orm(rough, metal, n=None, ao=None):
    if np.isscalar(rough): rough = np.full((n, n), rough)
    if np.isscalar(metal): metal = np.full(rough.shape, metal)
    if ao is None: ao = np.ones(rough.shape)
    return np.stack([ao, rough, metal], -1)

N = 1024
# ---------------------------------------------------------------- fibra de carbono twill 2x2 (16 mechas por tesela)
T = 16; cell = N // T
y, x = np.mgrid[0:N, 0:N]
ci, cj = y // cell, x // cell
warp = ((cj - ci) % 4) < 2                                 # mecha longitudinal encima
fu = (x % cell) / cell; fv = (y % cell) / cell
bump_w = np.sin(np.pi * fv)                                 # mecha horizontal: abombada a lo ancho
bump_f = np.sin(np.pi * fu)
h = np.where(warp, bump_w, bump_f) ** 0.6
fib = tile_noise(N, 0.4, 3)
fib_w = blur_tile(fib, 30, 0.5); fib_f = blur_tile(fib, 0.5, 30)    # filamentos a lo largo de cada mecha
fibres = np.where(warp, fib_w, fib_f); fibres /= fibres.std()
sheen = np.where(warp, 0.085 + 0.03 * bump_w, 0.045 + 0.02 * bump_f)
col = sheen + 0.008 * fibres
save(np.stack([col * 0.95, col * 0.97, col * 1.05], -1), 'carbono_color.jpg')
save(normal_from_height(h * 3.0 + 0.15 * fibres, 2.0), 'carbono_normal.jpg')
save(orm(np.clip(0.22 + 0.06 * (1 - h) + 0.02 * fibres, 0, 1), 0.0), 'carbono_orm.jpg')

# ---------------------------------------------------------------- plástico: granulado fino + variación lenta
grain = blur_tile(tile_noise(N, 0.2, 11), 1.2, 1.2); grain /= grain.std()
slow = blur_tile(tile_noise(N, 2.0, 12), 40, 40); slow /= slow.std()
save(normal_from_height(grain * 0.9, 1.0), 'plastico_normal.jpg')
for name, r0 in (('gris_claro', 0.58), ('gris_oscuro', 0.52), ('negro', 0.45), ('rotulo', 0.40), ('goma', 0.88), ('blanco', 0.32)):
    save(orm(np.clip(r0 + 0.035 * slow + 0.02 * grain, 0.05, 1), 0.0), f'plastico_{name}_orm.jpg')
# goma/nylon mate: grano más marcado
g2 = blur_tile(tile_noise(N, 0.2, 21), 2.0, 2.0); g2 /= g2.std()
save(normal_from_height(g2 * 1.6, 1.0), 'goma_normal.jpg')

# ---------------------------------------------------------------- metal cepillado (rayado a lo largo de U)
br = blur_tile(tile_noise(N, 0.1, 31), 60, 0.35); br /= br.std()
br2 = blur_tile(tile_noise(N, 0.1, 32), 200, 0.8); br2 /= br2.std()
save(normal_from_height(br * 0.6 + br2 * 0.4, 1.2), 'cepillado_normal.jpg')
save(orm(np.clip(0.30 + 0.06 * br + 0.04 * br2, 0.08, 1), 1.0), 'aluminio_orm.jpg')
save(orm(np.clip(0.36 + 0.07 * br + 0.04 * br2, 0.08, 1), 0.85), 'motor_orm.jpg')
c = 0.80 + 0.015 * br + 0.01 * br2
save(np.stack([c, c, c * 1.02], -1), 'aluminio_color.jpg')
c = 0.035 + 0.006 * br
save(np.stack([c, c, c * 1.05], -1), 'motor_color.jpg')

# ---------------------------------------------------------------- depósito: blanco hueso con marcas de nivel en relieve
D = 1024
base = np.array([0.925, 0.91, 0.865])
mott = blur_tile(tile_noise(D, 1.5, 41), 25, 25); mott /= mott.std()
col = base[None, None, :] * (1 + 0.012 * mott[..., None])
hmap = np.zeros((D, D))
img = Image.new('L', (D, D), 0); dr = ImageDraw.Draw(img)
font = ImageFont.truetype(FONT, 34)
# u: horizontal normalizada del lado del tanque; v: altura (0 abajo). Escala de 10 a 50 L en la franja u 0.70-0.80
x0, x1 = int(0.70 * D), int(0.78 * D)
for k, lit in enumerate((10, 20, 30, 40, 50)):
    v = 0.18 + k * 0.15
    yy = int((1 - v) * D)
    dr.rectangle([x0, yy - 3, x1, yy + 3], fill=255)
    dr.text((x1 + 10, yy - 18), f'{lit} L', font=font, fill=255)
    if k < 4:
        ym = int((1 - (v + 0.075)) * D); dr.rectangle([x0, ym - 2, x0 + (x1 - x0) // 2, ym + 2], fill=255)
dr.rectangle([x0, int((1 - 0.78) * D), x0 + 5, int((1 - 0.18) * D)], fill=255)
marks = np.asarray(img.filter(ImageFilter.GaussianBlur(1.2)), dtype=float) / 255
col = col * (1 - 0.30 * marks[..., None])
save(col, 'deposito_color.jpg')
save(normal_from_height(marks * 4.0 + 0.4 * grain[:D, :D], 1.5), 'deposito_normal.jpg')
save(orm(np.clip(0.30 + 0.03 * slow[:D, :D] - 0.08 * marks, 0, 1), 0.0), 'deposito_orm.jpg')

# ---------------------------------------------------------------- rótulos
def text_img(w, h, bg, fg, texts, size, path):
    im = Image.new('RGB', (w, h), bg); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, size)
    for (tx, ty, s, col2) in texts:
        bb = d.textbbox((0, 0), s, font=f)
        d.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - bb[1]), s, font=f, fill=col2)
    im.save(os.path.join(OUT, path), quality=92, subsampling=0)

# aro del motor: banda blanca, texto gris oscuro repetido 3 veces alrededor (U = vuelta completa)
text_img(2048, 128, (236, 236, 236), (40, 40, 40),
         [(2048 * (k + 0.5) / 3, 64, 'AGRAS  T50', (45, 47, 50)) for k in range(3)], 78, 'aro_rotulo_color.jpg')
# soporte del motor: gris claro con AGRAS en las caras laterales
text_img(1024, 1024, (181, 184, 186), (60, 62, 65), [(512, 512, 'AGRAS', (55, 57, 60))], 190, 'soporte_agras_color.jpg')
# aviso en la tapa trasera de la batería
im = Image.new('RGB', (1024, 1024), (16, 16, 17)); d = ImageDraw.Draw(im)
d.rectangle([90, 300, 934, 724], fill=(242, 194, 0))
d.polygon([(200, 640), (300, 400), (400, 640)], outline=(20, 20, 20), width=14)
d.text((288, 450), '!', font=ImageFont.truetype(FONT, 140), fill=(20, 20, 20))
f = ImageFont.truetype(FONT, 64)
d.text((450, 420), 'PRECAUCIÓN', font=f, fill=(20, 20, 20))
d.text((450, 520), 'Alta tensión', font=ImageFont.truetype(FONT, 52), fill=(20, 20, 20))
d.text((450, 590), 'Batería de vuelo', font=ImageFont.truetype(FONT, 44), fill=(20, 20, 20))
im.save(os.path.join(OUT, 'aviso_bateria_color.jpg'), quality=92, subsampling=0)

# ---------------------------------------------------------------- tepe: sustrato y rosetas de sedum
s = blur_tile(tile_noise(N, 0.6, 51), 1.5, 1.5); s /= s.std()
s2 = blur_tile(tile_noise(N, 1.6, 52), 12, 12); s2 /= s2.std()
peb = (blur_tile(tile_noise(N, 0.3, 53), 3, 3) > 1.4).astype(float)
col = np.stack([0.20 + 0.03 * s + 0.03 * s2, 0.115 + 0.02 * s + 0.02 * s2, 0.055 + 0.01 * s], -1)
col = col * (1 - peb[..., None]) + peb[..., None] * np.array([0.42, 0.38, 0.32])
save(col, 'sustrato_color.jpg')
save(normal_from_height(s * 1.5 + peb * 3, 1.0), 'sustrato_normal.jpg')
# rosetas: hojas carnosas radiales
im = Image.new('RGB', (N, N), (46, 92, 22)); d = ImageDraw.Draw(im)
r2 = np.random.default_rng(60)
for _ in range(170):
    cx, cy = r2.uniform(0, N, 2); R = r2.uniform(28, 60)
    hue = r2.choice([(70, 130, 30), (96, 150, 40), (120, 160, 50), (150, 70, 40), (60, 110, 25)])
    nl = int(r2.integers(7, 12)); a0 = r2.uniform(0, 6.28)
    for ring, sc in ((0, 1.0), (1, 0.62), (2, 0.32)):
        for k in range(nl):
            a = a0 + ring * 0.4 + 2 * np.pi * k / nl
            lx, ly = cx + np.cos(a) * R * sc * 0.55, cy + np.sin(a) * R * sc * 0.55
            rr = R * sc * 0.32
            shade = 1.0 + 0.12 * ring
            c2 = tuple(int(min(255, v * shade)) for v in hue)
            for ox in (-N, 0, N):
                for oy in (-N, 0, N):
                    d.ellipse([lx - rr + ox, ly - rr * 0.6 + oy, lx + rr + ox, ly + rr * 0.6 + oy], fill=c2, outline=tuple(int(v * 0.7) for v in hue))
im = im.filter(ImageFilter.GaussianBlur(0.8))
im.save(os.path.join(OUT, 'sedum_color.jpg'), quality=90, subsampling=0)
lum = np.asarray(im.convert('L'), dtype=float) / 255
save(normal_from_height(blur_tile(lum, 1.5, 1.5) * 6, 1.0), 'sedum_normal.jpg')

# ---------------------------------------------------------------- ajuste final para que cada GLB quede por debajo de 10 MB
a = np.asarray(Image.open(os.path.join(OUT, 'carbono_color.jpg'))).astype(float)   # más contraste en el tejido
m = a.mean((0, 1)); Image.fromarray(np.clip(m + (a - m) * 2.0, 0, 255).astype(np.uint8)).save(os.path.join(OUT, 'carbono_color.jpg'), quality=90, subsampling=0)
for f in os.listdir(OUT):
    size = None
    if f.endswith('_orm.jpg'): size = 512 if f.startswith('carbono') else 256
    if f in ('sedum_normal.jpg', 'goma_normal.jpg', 'sustrato_normal.jpg', 'cepillado_normal.jpg', 'plastico_normal.jpg', 'deposito_normal.jpg'): size = 512
    if size:
        Image.open(os.path.join(OUT, f)).resize((size, size), Image.LANCZOS).save(os.path.join(OUT, f), quality=90, subsampling=0)

print(sorted(os.listdir(OUT)))
