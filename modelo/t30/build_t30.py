# -*- coding: utf-8 -*-
# DJI Agras T30 (hexacóptero) de serie y con soportes portatepes, según el manual de usuario v1.4
# (p. 8 despliegue y vista superior, p. 11 descripción general, especificaciones: diagonal 2145 mm,
# hélices R3820 de 38", envolventes 2858 × 2685 × 790 / 2030 × 1866 × 790 / 1170 × 670 × 857).
# Unidades Blender: metros; cotas en mm con mm(). Ejes: +X proa, +Y izquierda, +Z arriba;
# origen en el centro de los rotores, a nivel del suelo.
# Uso:  MODELO = 'serie' | 'mod';  exec(open('build_t30.py').read());  build_all('A'|'B'|'C')
import bpy, bmesh, math, random, os, json, struct, re
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

T30_DIR = globals().get('T30_DIR', os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else '.')
exec(open(os.path.join(T30_DIR, 'helpers_t50.py'), encoding='utf-8').read())   # utilidades comunes con el T50

MODELO = globals().get('MODELO', 'serie')
ROOT = 'T30 de serie' if MODELO == 'serie' else 'T30 con portatepes'
PFX = 'T30 ' if MODELO == 'serie' else 'T30 mod '
GEAR = MODELO == 'serie'

# En una escena con el T50 se usan materiales propios ('T30 · ...') para no tocar los del T50
MAT_PREFIX = globals().get('MAT_PREFIX', '')
if MAT_PREFIX:
    _get_mat_base = get_mat
    def get_mat(name):
        MATS[MAT_PREFIX + name] = MATS[name]
        return _get_mat_base(MAT_PREFIX + name)

MATS.update({
    'Sustrato del tepe': dict(c=(0.18, 0.10, 0.05), r=0.95),
    'Sedum verde': dict(c=(0.16, 0.38, 0.07), r=0.6),
    'Sedum verde claro': dict(c=(0.40, 0.58, 0.16), r=0.6),
    'Sedum rojizo': dict(c=(0.50, 0.16, 0.10), r=0.6),
})

# ------------------------------------------------------------------ cotas (manual T30)
# Diagonal máxima entre ejes 2145 (M2–M5 y M3–M6). M1 delante y M4 detrás, en el eje del fuselaje.
# Con hélices de Ø965 (38") el disco barrido da exactamente 2685 (proa-popa) × 2858 (de lado a lado).
R_TIP = 482.5          # Ø965
R_PIN = 45.0
CHORD_S = 0.82
AX_F = 860.0           # M1 / M4 en x = ±860
DX, DY = 504.0, 946.5  # brazos diagonales: hypot(504, 946.5) = 1072.3 -> diagonal 2144.6
AXES = {'M1': (AX_F, 0.0), 'M2': (DX, DY), 'M3': (-DX, DY), 'M4': (-AX_F, 0.0), 'M5': (-DX, -DY), 'M6': (DX, -DY)}
HINGE = {'M1': (480.0, 0.0, 610.0), 'M4': (-480.0, 0.0, 610.0),
         'M2': (266.0, 263.0, 565.0), 'M6': (266.0, -263.0, 565.0),
         'M3': (-283.0, 263.0, 565.0), 'M5': (-283.0, -263.0, 565.0)}
SPIN = {'M1': 1, 'M2': -1, 'M3': 1, 'M4': -1, 'M5': 1, 'M6': -1}
ZM = 610.0             # base del motor
R_MOT = 70.5           # radio exterior del motor (Ø141): B = 2 × (946.5 + 70.5) = 2034 / 2 × (860 + 70.5) = 1861 (ficha 2030 × 1866)
SPRAY = ('M2', 'M3', 'M5', 'M6')     # 4 aspersores × 4 boquillas = 16 boquillas
FOLD_UP, FOLD_DOWN = None, math.radians(-20)   # inclinación en plegado C de M3/M5 (se ajusta a 857) y M2/M6

# Barriga (placa inferior) y fuselaje
BX0, BX1, BW = -360.0, 415.0, 222.0   # x de popa y proa, semiancho
ZB = 330.0                             # cara inferior de la barriga

# ------------------------------------------------------------------ fuselaje
def build_fuselaje():
    clear_coll(PFX + 'fuselaje'); c = coll(PFX + 'fuselaje')
    G, D, K, CF = 'Gris claro mate', 'Gris oscuro', 'Negro satinado', 'Fibra de carbono'
    xc = (BX0 + BX1) / 2
    box('Placa inferior de la barriga', ((BX0 + BX1 - 35) / 2, 0, ZB + 7.5), (BX1 - 35 - BX0, 2 * BW, 15), D, c, bev=5)
    for nm, sy in (('izquierdo', 1), ('derecho', -1)):
        cyl_between(f'Larguero superior {nm}', (-300, sy * 205, 560), (300, sy * 205, 560), 36, CF, c)
        cyl_between(f'Larguero inferior {nm}', (BX0 + 30, sy * 205, 370), (BX1 - 70, sy * 205, 370), 30, CF, c)
        for x in (-300, 300):
            vcyl(f'Montante {nm} {x}', x, sy * 205, 345, 560, 30, CF, c, segs=24)
    # Módulo delantero (aviónica, disipadores) con frente achaflanado
    loft('Carcasa delantera', [
        (ZB + 15, octo(BX1 - 15, 215, BW - 10, 40)),
        (430, octo(BX1, 215, BW, 55)),
        (560, octo(BX1 - 5, 215, BW - 5, 60)),
        (625, octo(BX1 - 45, 215, BW - 35, 70)),
    ], G, c, bev=14, segs=3, sub=1)
    for k, sy in enumerate((1, -1)):
        box(f'Disipador {k + 1}', (330, sy * 70, 628), (120, 70, 16), K, c, bev=4)
        for j in range(6):
            box(f'Aleta disipador {k + 1} {j + 1}', (330, sy * 70 - 30 + j * 12, 640), (112, 4, 12), K, c)
        vcyl(f'Pulsador delantero {k + 1}', 265, sy * 150, 620, 632, 40, K, c, segs=32, bev=3)
    lathe('Radar superior', 245, 0, [(0, 618), (62, 618), (60, 632), (46, 642), (0, 645)], D, c, segs=48)
    # Cámara FPV delantera (17) y frontal oscuro
    box('Frontal oscuro', (BX1 - 2, 0, 520), (16, 300, 120), K, c, bev=6)
    cyl_between('Cámara FPV delantera', (BX1, 0, 515), (BX1 + 22, 0, 515), 46, K, c, segs=32, bev=4)
    cyl_between('Lente cámara FPV delantera', (BX1 + 22, 0, 515), (BX1 + 25, 0, 515), 28, 'Cristal negro cámaras', c, segs=32)
    for k, sy in enumerate((1, -1)):
        box(f'Foco LED delantero {k + 1}', (BX1 + 4, sy * 95, 560), (6, 60, 14), 'LED blanco', c, bev=2)
    # Compartimento de la batería (16) y batería de vuelo con asa
    box('Compartimento de la batería', (-240, 0, 495), (240, 2 * BW - 30, 330), D, c, bev=16, segs=3)
    box('Batería de vuelo inteligente', (-240, 0, 655), (200, 380, 90), K, c, bev=12, segs=3)
    for k, a in enumerate((0.32, -0.32)):
        box(f'Nervio de la batería {k + 1}', (-240, 0, 702), (14, 400, 6), D, c, rot=Euler((0, 0, math.pi / 2 + a)))
    cyl_between('Asa de la batería', (-240, -110, 720), (-240, 110, 720), 22, K, c)
    for k, sy in enumerate((1, -1)):
        box(f'Soporte asa {k + 1}', (-240, sy * 110, 708), (26, 18, 24), K, c, bev=3)
        vcyl(f'Antena D-RTK {k + 1}', -320, sy * 170, 660, 770, 22, G, c, segs=24, bev=2)
        lathe(f'Cúpula antena D-RTK {k + 1}', -320, sy * 170, [(0, 760), (40, 760), (38, 775), (26, 786), (0, 790)], G, c, segs=32)
    # Cámara FPV trasera (18)
    box('Soporte cámara FPV trasera', (BX0 - 8, 0, 400), (20, 80, 60), K, c, bev=4)
    cyl_between('Cámara FPV trasera', (BX0 - 15, 0, 400), (BX0 - 35, 0, 400), 40, K, c, segs=32, bev=3)
    cyl_between('Lente cámara FPV trasera', (BX0 - 35, 0, 400), (BX0 - 38, 0, 400), 24, 'Cristal negro cámaras', c, segs=32)
    # Bisagras de los brazos (fijas al fuselaje)
    for nm, (hx, hy, hz) in HINGE.items():
        if nm in ('M1', 'M4'):
            sx = 1 if hx > 0 else -1
            x_body = BX1 - 60 if sx > 0 else BX0 + 60
            box(f'Soporte bisagra {nm}', ((x_body + hx) / 2, 0, hz - 25), (abs(hx - x_body) + 40, 90, 40), D, c, bev=8)
            box(f'Bisagra {nm}', (hx, 0, hz), (70, 84, 84), G, c, bev=12)
            cyl_between(f'Eje bisagra {nm}', (hx, -48, hz), (hx, 48, hz), 26, 'Metal motor', c, segs=24)
        else:
            sy = 1 if hy > 0 else -1
            box(f'Soporte bisagra {nm}', (hx, sy * (BW - 10 + abs(hy)) / 2, hz - 10), (70, abs(hy) - BW + 50, 60), D, c, bev=8)
            vcyl(f'Bisagra {nm}', hx, hy, hz - 32, hz + 45, 76, G, c, segs=40, bev=6)
            box(f'Seguro del brazo {nm}', (hx + (25 if hx > 0 else -25), hy + sy * 30, hz + 30), (40, 30, 18), 'Amarillo señal', c, bev=4)
    # Antenas OcuSync (20) bajo la barriga, a ambos lados
    for k, sy in enumerate((1, -1)):
        cyl_between(f'Antena OcuSync {k + 1}', (-120, sy * 200, ZB), (-120, sy * 200, ZB - 120), 14, K, c, segs=16, bev=2)
    # Radar digital omnidireccional (11) bajo la proa
    # (sin tren cuelga del travesaño superior delantero de los soportes, 30 mm más bajo)
    rx, dz = 300.0, (0.0 if GEAR else -42.0)
    if GEAR:
        box('Soporte del radar omnidireccional', (rx, 0, ZB - 6), (90, 90, 12), K, c, bev=3)
    else:
        box('Soporte del radar omnidireccional', (rx, 0, 287), (110, 60, 10), K, c, bev=3)
    lathe('Radar omnidireccional', rx, 0, [(0, 215 + dz), (60, 215 + dz), (74, 232 + dz), (76, 270 + dz), (70, 300 + dz), (55, 318 + dz), (0, 324 + dz)], G, c, segs=64)
    lathe('Franja del radar omnidireccional', rx, 0, [(0, 248 + dz), (77, 248 + dz), (77, 268 + dz), (0, 268 + dz)], K, c, segs=64)
    return c

def build_deposito():
    clear_coll(PFX + 'depósito'); c = coll(PFX + 'depósito')
    W = 'Blanco hueso'
    loft('Tanque de rociado', [
        (ZB + 15, octo(205, -115, 205, 30)),
        (450, octo(212, -118, 222, 45)),
        (640, octo(212, -118, 222, 50)),
        (690, octo(185, -100, 190, 45)),
    ], W, c, bev=16, segs=3, sub=1)
    box('Indicador de nivel de líquido', (40, BW - 14, 520), (230, 10, 150), 'Gris oscuro', c, bev=3)
    lathe('Boca roscada del tanque', 120, 110, [(0, 680), (55, 680), (55, 712), (0, 712)], 'Gris oscuro', c, segs=48)
    lathe('Tapa de llenado', 120, 110, [(0, 710), (62, 710), (64, 716), (62, 726), (54, 732), (0, 732)], 'Gris oscuro', c, segs=48)
    for k in range(4):
        a = k * math.pi / 2
        box(f'Nervio de la tapa {k + 1}', (120 + 32 * math.cos(a), 110 + 32 * math.sin(a), 731), (34, 8, 3), 'Gris claro mate', c, rot=Euler((0, 0, a)))
    vcyl('Tapón del indicador', 120, -110, 690, 705, 36, 'Gris oscuro', c, segs=32, bev=2)
    return c

def build_tren():
    clear_coll(PFX + 'tren'); c = coll(PFX + 'tren')
    T = 'Gris oscuro'
    prof = [(300, 240, 330), (322, 255, 210), (352, 268, 70), (318, 272, 25), (220, 272, 25), (-80, 272, 25),
            (-185, 272, 25), (-217, 268, 70), (-195, 255, 210), (-175, 240, 330)]
    for nm, sy in (('izquierdo', 1), ('derecho', -1)):
        tube_path(f'Tren de aterrizaje {nm}', [(x, sy * y, z) for x, y, z in prof], 34, T, c)
        for k, x in enumerate((265, -130)):
            cyl_between(f'Taco de goma {nm} {k + 1}', (x - 45, sy * 272, 25), (x + 45, sy * 272, 25), 50, 'Goma negra', c, segs=32, bev=6)
        for x in (300, -175):
            box(f'Abrazadera del tren {nm} {x}', (x, sy * 238, ZB - 12), (60, 56, 30), 'Negro satinado', c, bev=6)
    cyl_between('Travesaño delantero del tren', (338, -262, 130), (338, 262, 130), 26, T, c)
    cyl_between('Travesaño trasero del tren', (-205, -262, 130), (-205, 262, 130), 26, T, c)
    return c

# ------------------------------------------------------------------ soportes portatepes (sustituyen al tren)
FX, RX = 270.0, -290.0     # patas delantera y trasera (ejes)
TY = 210.0                 # vía 420 entre ejes
D = 30.0                   # tubo de aluminio Ø30
Z_SK = 15.0
SK_X0, SK_X1 = -345.0, 335.0   # patín 680
TRAV_X = (150.0, -170.0)
TEPE_X = -10.0

def build_soportes():
    clear_coll(PFX + 'soportes'); c = coll(PFX + 'soportes')
    A, N = 'Aluminio cepillado', 'Goma negra'
    zt = ZB - 8 - D / 2
    for pos, x in (('delantera', FX), ('trasera', RX)):
        nm_bar = 'delantero' if pos == 'delantera' else 'trasero'
        cyl_between(f'Travesaño superior {nm_bar}', (x, -TY, zt), (x, TY, zt), D, A, c, segs=32)
        for side, sy in (('izquierda', 1), ('derecha', -1)):
            vcyl(f'Pata {pos} {side}', x, sy * TY, Z_SK, zt, D, A, c, segs=32)
            box(f'Racor en codo {pos} {side}', (x, sy * TY, zt), (42, 42, 42), N, c, bev=12, segs=3)
            box(f'Racor en T pata {pos} {side}', (x, sy * TY, Z_SK), (46, 42, 30), N, c, bev=6, segs=2)
        for k, yb in enumerate((-110, 110)):
            box(f'Brida {pos} {k + 1}', (x, yb, (zt + ZB) / 2), (54, 40, ZB - zt), A, c, bev=3)
            box(f'Abrazadera {pos} {k + 1}', (x, yb, zt), (40, 36, 34), N, c, bev=10, segs=3)
            for bx in (-18, 18):
                vcyl(f'Tornillo brida {pos} {k + 1} {"ab"[bx > 0]}', x + bx, yb, ZB - 1, ZB + 4, 8, 'Metal motor', c, segs=12)
    for side, sy in (('izquierdo', 1), ('derecho', -1)):
        cyl_between(f'Patín {side}', (SK_X0, sy * TY, Z_SK), (SK_X1, sy * TY, Z_SK), D, A, c, segs=32)
        for k, x in enumerate((SK_X0, SK_X1)):
            cyl_between(f'Tapón patín {side} {k + 1}', (x - (6 if x < 0 else 0), sy * TY, Z_SK), (x + (6 if x > 0 else 0), sy * TY, Z_SK), D, N, c, segs=32, bev=2)
    for nm, tx in zip(('delantero', 'trasero'), TRAV_X):
        cyl_between(f'Travesaño inferior {nm}', (tx, -TY, Z_SK), (tx, TY, Z_SK), D, A, c, segs=32)
        for side, sy in (('izquierdo', 1), ('derecho', -1)):
            box(f'Racor en T travesaño {nm} {side}', (tx, sy * TY, Z_SK), (42, 46, 30), N, c, bev=6, segs=2)
    # Bandeja perforada 510 × 510 × 10 sobre patines y travesaños (cara superior z 40)
    zt0 = Z_SK + D / 2
    tray = box('Bandeja portatepes', (TEPE_X, 0, zt0 + 5), (510, 510, 10), A, c)
    bm = bmesh.new(); n = 11; pitch = 43
    for i in range(n):
        for j in range(n):
            bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=mm(11), radius2=mm(11), depth=mm(30),
                                  matrix=Matrix.Translation(mm(TEPE_X + (i - 5) * pitch, (j - 5) * pitch, zt0 + 5)))
    holes = finish('_agujeros', bm, ['Negro satinado'], c, smooth=False)
    m = tray.modifiers.new('Perforado', 'BOOLEAN'); m.object = holes; m.operation = 'DIFFERENCE'
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tray.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    old = tray.data; tray.modifiers.clear(); tray.data = me; bpy.data.meshes.remove(old)
    me.materials.clear(); me.materials.append(get_mat(A))
    bpy.data.objects.remove(holes, do_unlink=True)
    for k, (cx, cy, sx_, sy_) in enumerate([(0, 253.5, 510, 3), (0, -253.5, 510, 3), (253.5, 0, 3, 504), (-253.5, 0, 3, 504)]):
        box(f'Borde de la bandeja {k + 1}', (TEPE_X + cx, cy, zt0 + 20), (sx_, sy_, 20), A, c)
    return c

def build_carga():
    clear_coll(PFX + 'carga'); c = coll(PFX + 'carga')
    z0 = Z_SK + D / 2 + 10
    box('Tepe de sedum (sustrato)', (TEPE_X, 0, z0 + 30), (500, 500, 60), 'Sustrato del tepe', c, bev=4, segs=2)
    rnd = random.Random(7); bm = bmesh.new()
    for i in range(520):
        x = TEPE_X + rnd.uniform(-238, 238); y = rnd.uniform(-238, 238)
        r = rnd.uniform(9, 17); h = rnd.uniform(0.55, 1.0)
        zc = z0 + 60 + r * h * 0.55
        if zc + r * h > z0 + 80: zc = z0 + 80 - r * h
        mtx = Matrix.Translation(mm(x, y, zc)) @ Matrix.Rotation(rnd.uniform(0, 6.28), 4, 'Z') @ Matrix.Diagonal((1, 1, h, 1))
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=mm(r), matrix=mtx)
        mi = rnd.choice((0, 0, 1, 2))
        for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = mi
    finish('Tepe de sedum (plantas)', bm, ['Sedum verde', 'Sedum verde claro', 'Sedum rojizo'], c, angle=80)
    return c

# ------------------------------------------------------------------ rotores
def new_objs(before):
    return [o for o in bpy.data.objects if o.name not in before]

def build_rotor(nm, cfg, cb, cm, ch, ca):
    before = {o.name for o in bpy.data.objects}
    G, K = 'Gris claro mate', 'Negro satinado'
    ax, ay = AXES[nm]; hx, hy, hz = HINGE[nm]
    u = Vector((hx - ax, hy - ay)).normalized()       # del motor hacia la bisagra (planta)
    yaw = math.atan2(u.y, u.x)
    P = lambda d: (ax + u.x * d, ay + u.y * d)
    za = ZM - 25
    # brazo de fibra de carbono
    p0 = (*P(70), za)
    cyl_between(f'Brazo {nm}', p0, (hx, hy, hz), 50, 'Fibra de carbono', cb, segs=32)
    a3 = Vector((hx, hy, hz)) - Vector(p0); L = a3.length; d3 = a3.normalized()
    at = lambda s: tuple(Vector(p0) + d3 * s)
    cyl_between(f'Manguito de plegado {nm}', at(L - 150), at(L - 50), 62, G, cb, segs=32, bev=4)
    for k, s in enumerate((L - 175, L - 190)):
        cyl_between(f'Marca amarilla {nm} {k + 1}', at(s), at(s + 6), 52, 'Amarillo señal', cb, segs=32)
    # soporte del motor con rótulo, ESC con aletas e indicador
    box(f'Soporte del motor {nm}', (*P(78), ZM - 40), (70, 70, 80), G, cm, bev=10, rot=Euler((0, 0, yaw)))
    box(f'ESC {nm}', (*P(170), za), (110, 64, 70), K, cm, bev=6, rot=Euler((0, 0, yaw)))
    for k in range(5):
        off = -24 + k * 12
        px = ax + u.x * 170 - u.y * off; py = ay + u.y * 170 + u.x * off
        box(f'Aleta ESC {nm} {k + 1}', (px, py, za + 40), (100, 5, 12), K, cm, rot=Euler((0, 0, yaw)))
    led = {'M2': 'LED rojo', 'M6': 'LED verde', 'M3': 'LED blanco', 'M5': 'LED blanco'}.get(nm, 'LED verde')
    box(f'Indicador {nm}', (*P(170), za - 38), (60, 40, 6), led, cm, bev=2, rot=Euler((0, 0, yaw)))
    # góndola bajo el motor y motor (estátor 100 × 18)
    lathe(f'Góndola {nm}', ax, ay, [(0, ZM - 95), (40, ZM - 95), (58, ZM - 80), (64, ZM - 40), (66, ZM), (0, ZM)], K, cm, segs=48, angle=60)
    lathe(f'Motor {nm}', ax, ay, [(0, ZM), (R_MOT - 4, ZM), (R_MOT, ZM + 8), (R_MOT, ZM + 58), (R_MOT - 8, ZM + 68), (34, ZM + 72), (0, ZM + 72)], K, cm, segs=48, angle=50)
    lathe(f'Aro rótulo {nm}', ax, ay, [(0, ZM + 22), (R_MOT + 0.5, ZM + 22), (R_MOT + 0.5, ZM + 34), (0, ZM + 34)], 'Rótulo blanco', cm, segs=48)
    # hélice R3820: abrazadera, tapa y 2 palas plegables
    pa0 = (0.0 if nm in ('M1', 'M4') else math.pi / 2) if cfg == 'A' else yaw
    stadium(f'Abrazadera de hélice {nm}', ax, ay, ZM + 72, ZM + 86, R_PIN + 12, 22, pa0, K, ch)
    lathe(f'Tapa de hélice {nm}', ax, ay, [(0, ZM + 86), (30, ZM + 86), (27, ZM + 96), (14, ZM + 103), (0, ZM + 104)], G, ch, segs=32, angle=60)
    zb = ZM + 79
    for k, side in enumerate((1, -1)):
        pa = pa0 + (0 if side > 0 else math.pi)
        px, py = ax + R_PIN * math.cos(pa), ay + R_PIN * math.sin(pa)
        vcyl(f'Pasador {nm} {"ab"[k]}', px, py, zb - 10, zb + 10, 18, G, ch, segs=20)
        b = blade(f'Pala {nm} {"ab"[k]}', ch, spin=SPIN[nm], L=R_TIP - R_PIN, chord_max=80)
        b.location = mm(px, py, zb + (0 if cfg == 'A' else (10 if k else -10)))
        b.rotation_euler = Euler((0, 0, pa if cfg == 'A' else yaw))
    # aspersor bajo el motor: tubo, barra a lo largo del brazo, 2 válvulas y 4 boquillas
    if nm in SPRAY:
        zbar = ZM - 230
        vcyl(f'Bajante del aspersor {nm}', *P(80), zbar, za - 35, 22, G, ca, segs=20)
        e0, e1 = P(-40), P(80)
        cyl_between(f'Barra del aspersor {nm}', (*e0, zbar), (*e1, zbar), 20, G, ca, segs=20, bev=2)
        for k, (ex, ey) in enumerate((e0, e1)):
            box(f'Válvula de escape {nm} {k + 1}', (ex, ey, zbar - 5), (40, 40, 44), K, ca, bev=6, rot=Euler((0, 0, yaw)))
            for j, s in enumerate((-1, 1)):
                bx, by = ex - u.y * 22 * s, ey + u.x * 22 * s
                vcyl(f'Boquilla {nm} {k + 1} {j + 1}', bx, by, zbar - 52, zbar - 22, 18, 'Gris oscuro', ca, segs=16, bev=2)
                vcyl(f'Punta boquilla {nm} {k + 1} {j + 1}', bx, by, zbar - 58, zbar - 52, 12, 'Amarillo señal', ca, segs=16)
        sgn = 1 if hy > 0 else -1
        nx, ny = -u.y, u.x
        if nx * 0 + ny * sgn < 0: nx, ny = -nx, -ny
        cyl_between(f'Manguera {nm}', (hx - u.x * 60 + nx * 34, hy - u.y * 60 + ny * 34, hz - 5), (*P(100), za - 40), 12, 'Manguera turquesa', ca, segs=12)
    return new_objs(before)

def fold_matrix(nm, tilt):
    hx, hy, hz = HINGE[nm]; H = Vector(mm(hx, hy, hz))
    T = Matrix.Translation(H); Ti = Matrix.Translation(-H)
    if nm in ('M1', 'M4'):       # se abate hacia abajo, motor junto a la proa/popa
        return T @ Matrix.Rotation(math.radians(90 if nm == 'M1' else -90), 4, 'Y') @ Ti
    ax, ay = AXES[nm]
    cur = math.atan2(ay - hy, ax - hx)
    tgt = math.pi if nm in ('M2', 'M6') else 0.0      # M2/M6 hacia atrás, M3/M5 hacia delante
    Rz = Matrix.Rotation(tgt - cur, 4, 'Z')
    dirv = Vector((math.cos(tgt), math.sin(tgt), 0))
    axis = dirv.cross(Vector((0, 0, 1)))               # horizontal, perpendicular al brazo plegado
    Rt = Matrix.Rotation(tilt, 4, axis)                # tilt > 0 levanta el extremo
    return T @ Rt @ Rz @ Ti

def _zmax(objs, M):
    dg = bpy.context.evaluated_depsgraph_get(); z = -1e9
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        W = M @ o.matrix_world
        for v in me.vertices:
            z = max(z, (W @ v.co).z)
        oe.to_mesh_clear()
    return z * 1000

def build_rotores(cfg):
    for n in (PFX + 'brazos', PFX + 'motores', PFX + 'hélices', PFX + 'aspersión'):
        clear_coll(n)
    cb, cm, ch, ca = coll(PFX + 'brazos'), coll(PFX + 'motores'), coll(PFX + 'hélices'), coll(PFX + 'aspersión')
    for nm in AXES:
        objs = build_rotor(nm, cfg, cb, cm, ch, ca)
        if cfg != 'C':
            continue
        bpy.context.view_layer.update()
        if nm in ('M3', 'M5'):        # suben hacia delante por encima de la carcasa; inclinación ajustada al alto plegado 857
            lo, hi = 0.0, math.radians(25)
            for _ in range(30):
                mid = (lo + hi) / 2
                if _zmax(objs, fold_matrix(nm, mid)) < 857.0: lo = mid
                else: hi = mid
            tilt = (lo + hi) / 2
        elif nm in ('M2', 'M6'):
            tilt = FOLD_DOWN
        else:
            tilt = 0.0
        M = fold_matrix(nm, tilt)
        for o in objs:
            o.matrix_world = M @ o.matrix_world

# ------------------------------------------------------------------ conjunto, medición y exportación
def colls():
    base = (PFX + 'fuselaje', PFX + 'depósito', PFX + 'brazos', PFX + 'motores', PFX + 'hélices', PFX + 'aspersión')
    return base + ((PFX + 'tren',) if GEAR else (PFX + 'soportes', PFX + 'carga'))

def export_objects():
    return [o for cn in colls() if bpy.data.collections.get(cn) for o in bpy.data.collections[cn].objects]

def build_all(cfg):
    build_fuselaje(); build_deposito()
    if GEAR: build_tren()
    else: build_soportes(); build_carga()
    build_rotores(cfg)

def envelope():
    dg = bpy.context.evaluated_depsgraph_get()
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for o in export_objects():
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        for v in me.vertices:
            w = o.matrix_world @ v.co
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
        oe.to_mesh_clear()
    return lo * 1000, hi * 1000

def world_verts(o, dg):
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    vs = [o.matrix_world @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    oe.to_mesh_clear()
    return vs, polys

def checks(groups_a, groups_b):
    """Interferencias entre dos listas de colecciones (nombres sin prefijo)."""
    dg = bpy.context.evaluated_depsgraph_get(); data = {}
    def objs(gs): return [o for g in gs if bpy.data.collections.get(PFX + g) for o in bpy.data.collections[PFX + g].objects]
    for o in objs(groups_a) + objs(groups_b):
        vs, ps = world_verts(o, dg)
        if ps: data[o.name] = BVHTree.FromPolygons(vs, ps)
    hits = []
    for a in objs(groups_a):
        for b in objs(groups_b):
            if a.name in data and b.name in data and a != b and data[a.name].overlap(data[b.name]):
                hits.append((a.name, b.name))
    return hits

def clean_glb_names(path):
    with open(path, 'rb') as f: data = f.read()
    magic, ver, total = struct.unpack_from('<III', data, 0)
    jlen, jtype = struct.unpack_from('<II', data, 12)
    js = json.loads(data[20:20 + jlen].decode('utf-8'))
    for key in ('nodes', 'meshes', 'materials'):
        for it in js.get(key, []):
            if 'name' in it: it['name'] = re.sub(r'\.\d{3}$', '', it['name'])
    nj = json.dumps(js, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    nj += b' ' * ((4 - len(nj) % 4) % 4)
    rest = data[20 + jlen:]
    out = struct.pack('<III', magic, ver, 12 + 8 + len(nj) + len(rest)) + struct.pack('<II', len(nj), jtype) + nj + rest
    with open(path, 'wb') as f: f.write(out)
