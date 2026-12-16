# -*- coding: utf-8 -*-
# DJI Agras T50 de serie, según el manual (págs. 9 y 37). Unidades Blender: metros; cotas en mm con mm().
# Ejes: +X proa, +Y izquierda, +Z arriba; origen en el centro entre ejes de rotor, a nivel del suelo.
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler

def mm(*v):
    return v[0] * 0.001 if len(v) == 1 else Vector([x * 0.001 for x in v])

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

MATS = {
    'Gris claro mate':        dict(c=srgb('#B5B8BA'), r=0.55),
    'Gris oscuro':            dict(c=srgb('#3A3D40'), r=0.5),
    'Blanco hueso':           dict(c=srgb('#ECE8DD'), r=0.25, coat=0.4),
    'Negro satinado':         dict(c=(0.022, 0.022, 0.025), r=0.42),
    'Fibra de carbono':       dict(c=(0.035, 0.035, 0.04), r=0.28, m=0.25, coat=1.0, carbon=True),
    'Aluminio cepillado':     dict(c=(0.80, 0.80, 0.82), r=0.30, m=1.0, aniso=0.7),
    'Cristal negro cámaras':  dict(c=(0.005, 0.005, 0.007), r=0.03, coat=1.0, ior=1.6),
    'LED blanco':             dict(c=(1, 1, 1), r=0.3, e=(1.0, 0.97, 0.9), es=4),
    'LED verde':              dict(c=(0.1, 1, 0.2), r=0.3, e=(0.1, 1.0, 0.2), es=10),
    'LED rojo':               dict(c=(1, 0.1, 0.05), r=0.3, e=(1.0, 0.08, 0.04), es=10),
    'Rótulo blanco':          dict(c=(0.92, 0.92, 0.92), r=0.4),
    'Amarillo señal':         dict(c=srgb('#F2C200'), r=0.45),
    'Naranja puntas hélice':  dict(c=(1.0, 0.30, 0.02), r=0.40),
    'Manguera turquesa':      dict(c=(0.0, 0.60, 0.62), r=0.35),
    'Metal motor':            dict(c=(0.25, 0.25, 0.27), r=0.35, m=0.9),
    'Goma negra':             dict(c=(0.015, 0.015, 0.015), r=0.85),
}

def get_mat(name):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    p = MATS[name]
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type not in ('BSDF_PRINCIPLED', 'OUTPUT_MATERIAL'):
            nt.nodes.remove(n)
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    def s(k, v):
        i = b.inputs.get(k)
        if i is not None:
            i.default_value = v
    s('Base Color', (*p['c'], 1)); s('Roughness', p['r']); s('Metallic', p.get('m', 0.0))
    s('Coat Weight', p.get('coat', 0.0)); s('Coat Roughness', 0.08)
    s('Anisotropic', p.get('aniso', 0.0)); s('IOR', p.get('ior', 1.5))
    if 'e' in p:
        s('Emission Color', (*p['e'], 1)); s('Emission Strength', p['es'])
    else:
        s('Emission Strength', 0.0)
    if p.get('carbon'):
        tc = nt.nodes.new('ShaderNodeTexCoord'); ch = nt.nodes.new('ShaderNodeTexChecker')
        ch.inputs['Scale'].default_value = 180.0
        ch.inputs['Color1'].default_value = (0.03, 0.03, 0.035, 1)
        ch.inputs['Color2'].default_value = (0.075, 0.075, 0.085, 1)
        nt.links.new(tc.outputs['Object'], ch.inputs['Vector'])
        nt.links.new(ch.outputs['Color'], b.inputs['Base Color'])
    mat.diffuse_color = (*p['c'], 1)
    return mat

# ------------------------------------------------------------------ utilidades
ROOT = 'T50 de serie'
PFX = 'T50 '
GEAR = True     # False: sin tren (versión modificada)
def coll(name):
    root = bpy.data.collections.get(ROOT)
    if root is None:
        root = bpy.data.collections.new(ROOT); bpy.context.scene.collection.children.link(root)
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name); root.children.link(c)
    return c

def clear_coll(name):
    c = bpy.data.collections.get(name)
    if c:
        for o in list(c.objects):
            me = o.data if o.type == 'MESH' else None
            bpy.data.objects.remove(o, do_unlink=True)
            if me and me.users == 0:
                bpy.data.meshes.remove(me)

def finish(name, bm, mats, c, smooth=True, angle=35):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(get_mat(m))
    ob = bpy.data.objects.new(name, me)
    c.objects.link(ob)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
        try:
            me.set_sharp_from_angle(angle=math.radians(angle))
        except Exception:
            pass
    return ob

def bevel(ob, w, segs=3, angle=40):
    m = ob.modifiers.new('Bisel', 'BEVEL'); m.width = w; m.segments = segs
    m.limit_method = 'ANGLE'; m.angle_limit = math.radians(angle)
    return m

def subsurf(ob, lv=2):
    m = ob.modifiers.new('Subdivisión', 'SUBSURF'); m.levels = lv; m.render_levels = lv
    return m

def box(name, center_mm, size_mm, mat, c, bev=0, segs=3, rot=None, sub=0):
    bm = bmesh.new()
    S = Matrix.Diagonal((*mm(*size_mm), 1.0))
    R = (rot.to_matrix().to_4x4() if rot else Matrix.Identity(4))
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(mm(*center_mm)) @ R @ S)
    ob = finish(name, bm, [mat], c)
    if bev: bevel(ob, mm(bev), segs)
    if sub: subsurf(ob, sub)
    return ob

def cyl_between(name, p0_mm, p1_mm, d_mm, mat, c, segs=32, bev=0, d2_mm=None):
    p0, p1 = mm(*p0_mm), mm(*p1_mm)
    v = p1 - p0
    R = Vector((0, 0, 1)).rotation_difference(v.normalized()).to_matrix().to_4x4()
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=mm(d_mm) / 2, radius2=mm(d2_mm if d2_mm else d_mm) / 2,
                          depth=v.length, matrix=Matrix.Translation((p0 + p1) / 2) @ R)
    ob = finish(name, bm, [mat], c)
    if bev: bevel(ob, mm(bev), 2)
    return ob

def vcyl(name, x, y, z0, z1, d, mat, c, segs=48, bev=0):
    return cyl_between(name, (x, y, z0), (x, y, z1), d, mat, c, segs, bev)

def lathe(name, x, y, prof, mat, c, segs=48, angle=50):
    """Sólido de revolución alrededor del eje vertical en (x, y); prof = [(r, z)] de abajo arriba (mm)."""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        if r < 1e-6:
            rings.append([bm.verts.new(mm(x, y, z))])
        else:
            rings.append([bm.verts.new(mm(x + r * math.cos(2 * math.pi * k / segs),
                                          y + r * math.sin(2 * math.pi * k / segs), z)) for k in range(segs)])
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1:
            for k in range(segs): bm.faces.new([a[0], b[k], b[(k + 1) % segs]])
        elif len(b) == 1:
            for k in range(segs): bm.faces.new([a[k], b[0], a[(k + 1) % segs]])
        else:
            for k in range(segs): bm.faces.new([a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]])
    if len(rings[0]) > 1: bm.faces.new(list(reversed(rings[0])))
    if len(rings[-1]) > 1: bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(name, bm, [mat], c, angle=angle)

def loft(name, sections, mat, c, bev=0, sub=0, segs=3):
    """Une secciones horizontales (lista de (z, [(x, y), ...]) con el mismo nº de puntos, antihorario)."""
    bm = bmesh.new(); rings = []
    for z, pts in sections:
        rings.append([bm.verts.new(mm(px, py, z)) for px, py in pts])
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]])
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = finish(name, bm, [mat], c)
    if bev: bevel(ob, mm(bev), segs)
    if sub: subsurf(ob, sub)
    return ob

def octo(cx_front, cx_back, half_w, ch_front, ch_back=0, half_w_front=None):
    """Planta de 8 puntos (antihoraria) con esquinas achaflanadas."""
    hf = half_w if half_w_front is None else half_w_front
    return [(cx_front, -hf + ch_front), (cx_front, hf - ch_front), (cx_front - ch_front, half_w),
            (cx_back + ch_back, half_w), (cx_back, half_w - ch_back), (cx_back, -half_w + ch_back),
            (cx_back + ch_back, -half_w), (cx_front - ch_front, -half_w)]

def stadium(name, cx, cy, z0, z1, L, w, ang, mat, c, n=10):
    a = L - w / 2; r = w / 2; pts = []
    for i in range(n + 1):
        t = -math.pi / 2 + math.pi * i / n; pts.append((a + r * math.cos(t), r * math.sin(t)))
    for i in range(n + 1):
        t = math.pi / 2 + math.pi * i / n; pts.append((-a + r * math.cos(t), r * math.sin(t)))
    ca, sa = math.cos(ang), math.sin(ang)
    pts = [(cx + px * ca - py * sa, cy + px * sa + py * ca) for px, py in pts]
    bm = bmesh.new()
    bot = [bm.verts.new(mm(px, py, z0)) for px, py in pts]
    top = [bm.verts.new(mm(px, py, z1)) for px, py in pts]
    bm.faces.new(list(reversed(bot))); bm.faces.new(top)
    k = len(pts)
    for i in range(k):
        j = (i + 1) % k; bm.faces.new([bot[i], bot[j], top[j], top[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(name, bm, [mat], c)

def tube_path(name, pts_mm, d_mm, mat, c, kind='BEZIER'):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts_mm) - 1)
    for bp, p in zip(sp.bezier_points, pts_mm):
        bp.co = mm(*p); bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.bevel_depth = mm(d_mm) / 2; cu.bevel_resolution = 4; cu.resolution_u = 20; cu.use_fill_caps = True
    tmp = bpy.data.objects.new('_tmp', cu); c.objects.link(tmp)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp, do_unlink=True); bpy.data.curves.remove(cu)
    me.name = name; me.materials.clear(); me.materials.append(get_mat(mat))
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); c.objects.link(ob)
    return ob

# ------------------------------------------------------------------ pala de 54"
R_TIP = 687.5          # diámetro de giro 1375
R_PIN = 55.0
BLADE_L = R_TIP - R_PIN
CHORD_S = 1.0          # escala de cuerda de las palas
BAR_U, BAR_L = 82.5, 95.0      # semilongitud de las abrazaderas superior/inferior
C_HEAD = (481.0, 298.5, 690, 742)   # plegado C: |x|, |y| de las cabezas, zc delanteras, zc traseras
C_FOLD_V2 = False      # plegado C compacto (variante medidas del proyecto)
TANK_DZ = 0.0         # desplazamiento vertical de la parte alta del depósito y la tapa

def blade(name, c, spin=1, L=BLADE_L, chord_max=95):
    n, M = 24, 16
    def chord(u):
        pts = [(0, 46), (0.07, 56), (0.30, chord_max), (0.70, 72), (0.93, 46), (1.0, 22)]
        for (u0, c0), (u1, c1) in zip(pts, pts[1:]):
            if u <= u1:
                return (c0 + (c1 - c0) * (u - u0) / (u1 - u0)) * CHORD_S
        return pts[-1][1] * CHORD_S
    bm = bmesh.new(); rings = []
    for i in range(n):
        u = (i / (n - 1)) ** 0.9
        x = u * L; ch = chord(u)
        tr = 0.20 - 0.12 * min(1, u / 0.6)
        tw = math.radians(20 * (1 - u) + 4 * u) * spin
        ring = []
        for k in range(M):
            a = 2 * math.pi * k / M
            yy = ch / 2 * math.cos(a)
            zz = ch * tr / 2 * math.sin(a) + 0.035 * ch * (1 - math.cos(a) ** 2) * (0 if u < 0.05 else 1)
            ring.append(bm.verts.new(mm(x, yy * math.cos(tw) - zz * math.sin(tw), yy * math.sin(tw) + zz * math.cos(tw))))
        rings.append((u, ring))
    for (u0, r0), (u1, r1) in zip(rings, rings[1:]):
        for k in range(M):
            f = bm.faces.new([r0[k], r0[(k + 1) % M], r1[(k + 1) % M], r1[k]])
            f.material_index = 1 if u0 >= 0.88 else 0
    f = bm.faces.new(list(reversed(rings[0][1]))); f.material_index = 0
    f = bm.faces.new(rings[-1][1]); f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(name, bm, ['Negro satinado', 'Naranja puntas hélice'], c, angle=60)

# ------------------------------------------------------------------ cotas de serie (manual p. 37)
L3 = 1425.0; L1 = 1710.0; L2 = 1645.0
# M1 delante-derecha, M2 delante-izquierda, M3 detrás-izquierda, M4 detrás-derecha (vista superior del manual)
AXES = {'M1': (L3 / 2, -L1 / 2), 'M2': (L3 / 2, L1 / 2), 'M3': (-L3 / 2, L2 / 2), 'M4': (-L3 / 2, -L2 / 2)}
HINGE = {'M1': (292, -205, 523), 'M2': (292, 205, 523), 'M3': (-229, 205, 618), 'M4': (-229, -205, 618)}
ZC = {'M1': 495, 'M2': 495, 'M3': 590, 'M4': 590}     # centro de la góndola (perfil lateral)
SPIN = {'M1': 1, 'M2': -1, 'M3': 1, 'M4': -1}

# ------------------------------------------------------------------ fuselaje y depósito (comunes)
def build_fuselaje():
    clear_coll(PFX + 'fuselaje'); c = coll(PFX + 'fuselaje')
    G, K, CF = 'Gris claro mate', 'Negro satinado', 'Fibra de carbono'
    # Bastidor central
    for nm, sy in (('izquierda', 1), ('derecha', -1)):
        box(f'Bastidor central placa {nm}', (30, sy * 190, 515), (560, 18, 90), CF, c, bev=5)
    box('Bastidor central placa inferior', (30, 0, 462), (560, 380, 14), 'Gris oscuro', c, bev=5)
    for k, x in enumerate((-180, 60, 250)):
        cyl_between(f'Tubo transversal {k + 1}', (x, -190, 540), (x, 190, 540), 36, CF, c)
    # Bastidor delantero y trasero con las bisagras de los brazos
    for nm, (hx, hy, hz) in HINGE.items():
        if hx > 0:
            box(f'Bisagra {nm}', (hx, hy, hz), (90, 70, 90), G, c, bev=10)
        else:
            box(f'Torre trasera {nm}', (hx, hy, 565), (90, 70, 200), G, c, bev=12)
            box(f'Bisagra {nm}', (hx, hy, hz), (95, 80, 80), G, c, bev=10)
    box('Bastidor delantero', (290, 0, 505), (60, 380, 70), 'Gris oscuro', c, bev=8)
    box('Bastidor trasero', (-235, 0, 515), (60, 380, 90), 'Gris oscuro', c, bev=8)
    # Cubierta frontal: frente inclinado hacia atrás arriba, facetado, estrecha hacia la barbilla
    loft('Cubierta frontal', [
        (385, octo(452, 276, 135, 45, 0, 95)),
        (470, octo(498, 270, 165, 55)),
        (600, octo(468, 270, 174, 60)),
    ], G, c, bev=14, segs=3, sub=1)
    # "Ojos" negros con dos LED cada uno, a la altura de los brazos
    ang = math.atan2(30, 130)
    for side, sy in (('izquierdo', 1), ('derecho', -1)):
        yaw = sy * math.radians(16)
        R = Euler((0, -ang, yaw))
        cen = Vector((482 - 14, sy * 112, 528))
        box(f'Ojo {side}', tuple(cen), (26, 96, 52), K, c, bev=12, segs=3, rot=R)
        nrm = R.to_matrix() @ Vector((1, 0, 0)); lat = R.to_matrix() @ Vector((0, 1, 0))
        for k, dy in enumerate((-22, 22)):
            p = cen + nrm * 12 + lat * dy
            cyl_between(f'Visión binocular frontal {side} {k + 1}', tuple(p), tuple(p + nrm * 4), 26, 'Cristal negro cámaras', c, segs=32)
            cyl_between(f'Foco LED {side} {k + 1}', tuple(p + nrm * 0.5), tuple(p + nrm * 2.5), 29, 'LED blanco', c, segs=32)
    # Barbilla: cámara FPV y visión binocular inferior
    box('Visión binocular inferior', (405, 0, 382), (60, 150, 22), K, c, bev=6)
    for k, dy in enumerate((-48, 48)):
        vcyl(f'Lente binocular inferior {k + 1}', 410, dy, 368, 372, 22, 'Cristal negro cámaras', c, segs=24)
    vcyl('Soporte cámara FPV', 445, 0, 365, 392, 40, K, c, segs=24)
    cyl_between('Cámara FPV', (430, 0, 352), (475, 0, 352), 44, K, c, segs=32, bev=4)
    cyl_between('Lente cámara FPV', (475, 0, 352), (480, 0, 352), 28, 'Cristal negro cámaras', c, segs=32)
    # Radar frontal: cilindro gris Ø120 × 150 con franja oscura arriba
    vcyl('Radar frontal', 375, 0, 597, 747, 120, G, c, segs=64, bev=6)
    vcyl('Franja del radar frontal', 375, 0, 712, 738, 122, K, c, segs=64)
    vcyl('Base del radar frontal', 375, 0, 585, 605, 140, K, c, segs=48, bev=3)
    # Aviónica y batería traseras
    box('Aviónica', (-188, 0, 640), (125, 340, 180), K, c, bev=10)
    for k in range(9):
        box(f'Aleta aviónica {k + 1}', (-188, -128 + k * 32, 735), (110, 6, 14), K, c)
    box('Batería de vuelo inteligente', (-340, 0, 595), (180, 320, 300), 'Gris oscuro', c, bev=22, segs=4)
    box('Tapa trasera de la batería', (-432, 0, 595), (10, 270, 250), K, c, bev=4)
    cyl_between('Asa de la batería', (-340, -100, 760), (-340, 100, 760), 22, K, c)
    for k, sy in enumerate((-1, 1)):
        box(f'Soporte asa {k + 1}', (-340, sy * 100, 750), (24, 18, 26), K, c, bev=3)
        box(f'Antena OcuSync interna {k + 1}', (-437, sy * 105, 600), (4, 34, 150), G, c, bev=1)
        vcyl(f'Antena D-RTK {k + 1}', -300, sy * 160, 730, 785, 50, G, c, segs=32, bev=6)
        cyl_between(f'Antena OcuSync externa {k + 1}', (160, sy * 120, 300), (160, sy * 120, 462), 14, K, c, segs=16, bev=2)
    # Radar trasero: con tren va colgado del travesaño trasero (build_tren); sin tren lo coloca el script modificado
    return c

def build_deposito():
    clear_coll(PFX + 'depósito'); c = coll(PFX + 'depósito')
    W = 'Blanco hueso'
    loft('Tanque de rociado', [
        (230, octo(130, -10, 85, 25)),
        (330, octo(220, -60, 120, 40)),
        (470, octo(262, -110, 150, 50)),
        (560, octo(268, -118, 200, 70)),
        (700 + TANK_DZ, octo(270, -125, 205, 80)),
        (770 + TANK_DZ, octo(230, -110, 180, 70)),
    ], W, c, bev=18, segs=3, sub=1)
    box('Lomo del tanque', (40, 0, 772 + TANK_DZ), (280, 80, 26), 'Gris claro mate', c, bev=10, segs=3)
    lathe('Boca roscada del tanque', 50, 110, [(0, 760 + TANK_DZ), (58, 760 + TANK_DZ), (58, 800 + TANK_DZ), (0, 800 + TANK_DZ)], 'Gris oscuro', c, segs=48)
    lathe('Tapa de llenado', 50, 110, [(0, 798 + TANK_DZ), (64, 798 + TANK_DZ), (66, 804 + TANK_DZ), (64, 814 + TANK_DZ), (56, 820 + TANK_DZ), (0, 820 + TANK_DZ)], 'Gris oscuro', c, segs=48)
    for k in range(4):
        a = k * math.pi / 2
        box(f'Nervio de la tapa {k + 1}', (50 + 34 * math.cos(a), 110 + 34 * math.sin(a), 818 + TANK_DZ), (36, 8, 3), "Gris claro mate", c, rot=Euler((0, 0, a)))
    # Bombas de suministro (impulsor) bajo el tanque
    box('Colector de bombas', (60, 0, 215), (120, 160, 30), 'Negro satinado', c, bev=6)
    for k, sy in enumerate((-1, 1)):
        cyl_between(f'Bomba de suministro {k + 1}', (60, sy * 30, 175), (60, sy * 115, 175), 72, 'Negro satinado', c, segs=32, bev=5)
        cyl_between(f'Motor de bomba {k + 1}', (60, sy * 115, 175), (60, sy * 140, 175), 50, 'Gris oscuro', c, segs=32, bev=3)
    return c

def build_tren():
    """Tren del T50: por lado dos patas casi verticales y un patín de tubo doblado en «M» aplastada:
    pie delantero y trasero con codo redondeado, joroba trapezoidal entre los pies y puntas levantadas por fuera.
    Travesaño trasero alto con el radar trasero (cilindro gris claro) colgando por debajo hacia la izquierda."""
    clear_coll(PFX + 'tren'); c = coll(PFX + 'tren')
    T, K = 'Gris oscuro', 'Negro satinado'
    YT = 290.0                                   # vía: patín a ±290
    XF, XR = 275.0, -328.0                       # pies (apoyos) delantero y trasero
    ZT = 22.0                                    # eje del tubo en el pie (Ø36: cara inferior a 4 mm, el taco apoya en 0)
    skid = [(XF + 135, 112), (XF + 118, 62), (XF + 72, ZT + 3), (XF, ZT), (XF - 55, ZT + 6), (XF - 105, 70),
            (XF - 140, 122), (XF - 160, 128), (XR + 180, 128), (XR + 155, 122), (XR + 115, 70), (XR + 60, ZT + 6),
            (XR, ZT), (XR - 72, ZT + 3), (XR - 118, 62), (XR - 135, 112)]
    legF = [(345, 462), (343, 300), (322, 120), (XF + 12, ZT + 20)]      # pata delantera, casi vertical
    legR = [(-300, 478), (-308, 300), (-322, 120), (XR - 6, ZT + 20)]    # pata trasera, algo inclinada hacia atrás
    for nm, sy in (('izquierdo', 1), ('derecho', -1)):
        tube_path(f'Patín del tren {nm}', [(x, sy * YT, z) for x, z in skid], 36, T, c)
        tube_path(f'Pata delantera del tren {nm}', [(x, sy * YT, z) for x, z in legF], 34, T, c)
        tube_path(f'Pata trasera del tren {nm}', [(x, sy * YT, z) for x, z in legR], 34, T, c)
        for k, x in enumerate((XF, XR)):          # zapata de goma bajo cada pie y racor negro de la unión pata-patín
            box(f'Taco de goma {nm} {k + 1}', (x, sy * YT, 7), (64, 40, 14), 'Goma negra', c, bev=6)
            cyl_between(f'Racor del pie {nm} {k + 1}', (x + (12 if k == 0 else -6), sy * YT, ZT + 22), (x + (12 if k == 0 else -6), sy * YT, ZT + 62), 46, K, c, segs=24, bev=4)
        # racores/abrazaderas negras de plástico al bastidor
        box(f'Abrazadera delantera {nm}', (345, sy * YT, 462), (62, 58, 44), K, c, bev=6)
        box(f'Abrazadera trasera {nm}', (-300, sy * YT, 478), (62, 58, 44), K, c, bev=6)
        cyl_between(f'Brazo del tren delantero {nm}', (345, sy * 190, 470), (345, sy * 268, 470), 30, T, c)
        cyl_between(f'Brazo del tren trasero {nm}', (-300, sy * 190, 485), (-300, sy * 268, 485), 30, T, c)
        # racores en T de los travesaños
        cyl_between(f'Racor del travesaño delantero {nm}', (343, sy * YT, 280), (343, sy * YT, 320), 46, K, c, segs=24, bev=4)
        cyl_between(f'Racor del travesaño trasero {nm}', (-308, sy * YT, 280), (-308, sy * YT, 320), 46, K, c, segs=24, bev=4)
    cyl_between('Travesaño delantero del tren', (343, -YT, 300), (343, YT, 300), 28, T, c)
    cyl_between('Travesaño trasero del tren', (-308, -YT, 300), (-308, YT, 300), 28, T, c)
    # radar trasero: cilindro gris claro Ø150 × 220, eje horizontal (Y), colgando del travesaño trasero
    RX, RZ, RY0, RY1 = -308.0, 300.0 - 14 - 32 - 75, 20.0, 240.0
    for k, y in enumerate((60.0, 200.0)):
        box(f'Soporte del radar trasero {k + 1}', (RX, y, 300 - 14 - 16), (40, 26, 34), K, c, bev=4)
    cyl_between('Radar trasero', (RX, RY0, RZ), (RX, RY1 - 12, RZ), 150, 'Gris claro mate', c, segs=48, bev=6)
    cyl_between('Tapa del radar trasero', (RX, RY1 - 12, RZ), (RX, RY1, RZ), 146, 'Gris oscuro', c, segs=48, bev=3)
    return c

# ------------------------------------------------------------------ brazos, motores, hélices, aspersión
def head_layout(cfg, nm):
    ax, ay = AXES[nm]; zc = ZC[nm]
    if cfg == 'C':   # plegado: brazos delanteros hacia atrás y traseros hacia delante, cabezas elevadas
        sx = 1 if ax > 0 else -1; sy = 1 if ay > 0 else -1
        ax, ay = -sx * C_HEAD[0], sy * (C_HEAD[4] if len(C_HEAD) > 4 and sx > 0 else C_HEAD[1])
        zc = C_HEAD[2] if sx > 0 else C_HEAD[3]
    return ax, ay, zc

def build_rotores(cfg):
    for n in (PFX + 'brazos', PFX + 'motores', PFX + 'hélices', PFX + 'aspersión'):
        clear_coll(n)
    cb, cm, ch, ca = coll(PFX + 'brazos'), coll(PFX + 'motores'), coll(PFX + 'hélices'), coll(PFX + 'aspersión')
    G, K = 'Gris claro mate', 'Negro satinado'
    for nm in AXES:
        ax, ay, zc = head_layout(cfg, nm)
        hx, hy, hz = HINGE[nm]
        if cfg == 'C' and C_FOLD_V2:   # rótula de plegado desplazada hacia fuera: el brazo pasa por fuera del depósito
            sg = 1 if hy > 0 else -1
            hy_c = sg * (235.0 if hx > 0 else 300.0)
            hz_c = hz if hx > 0 else 720.0          # traseros suben: cruzan por encima de los delanteros (≥ 59 mm entre ejes)
            # en L: primero hacia fuera a la altura de la bisagra y luego vertical (deja paso al brazo del otro lado)
            box(f'Rótula de plegado {nm}', (hx, (hy + hy_c) / 2, hz), (64, abs(hy_c - hy) + 64, 64), 'Gris claro mate', coll(PFX + 'brazos'), bev=10)
            if abs(hz_c - hz) > 1:
                box(f'Montante de rótula {nm}', (hx, hy_c, (hz + hz_c) / 2), (64, 64, abs(hz_c - hz) + 64), 'Gris claro mate', coll(PFX + 'brazos'), bev=10)
            hy, hz = hy_c, hz_c
        za = zc + 28
        u = Vector((hx - ax, hy - ay)).normalized()           # hacia la bisagra (en planta)
        yaw = math.atan2(u.y, u.x)
        P = lambda dist: (ax + u.x * dist, ay + u.y * dist)
        # --- brazo
        p0 = (*P(255), za)
        cyl_between(f'Brazo {nm}', p0, (hx, hy, hz), 50, 'Fibra de carbono', cb, segs=32)
        a3 = (Vector((hx, hy, hz)) - Vector(p0)); L = a3.length; d3 = a3.normalized()
        at = lambda s: tuple(Vector(p0) + d3 * s)
        cyl_between(f'Manguito junto a la góndola {nm}', at(0), at(55), 62, G, cb, segs=32, bev=3)
        cyl_between(f'Manguito de plegado {nm}', at(L - 170), at(L - 70), 68, G, cb, segs=32, bev=4)
        for k, s in enumerate((L - 200, L - 216)):
            cyl_between(f'Marca amarilla {nm} {k + 1}', at(s), at(s + 6), 52, 'Amarillo señal', cb, segs=32)
        # --- soporte del motor (gris) y ESC con aletas
        box(f'Soporte del motor {nm}', (*P(108), zc + 18), (80, 82, 100), G, cm, bev=10, rot=Euler((0, 0, yaw)))
        box(f'ESC {nm}', (*P(196), za), (100, 86, 86), K, cm, bev=6, rot=Euler((0, 0, yaw)))
        for k in range(6):
            off = -35 + k * 14
            px = ax + u.x * 196 - u.y * off; py = ay + u.y * 196 + u.x * off
            box(f'Aleta ESC {nm} {k + 1}', (px, py, za + 48), (94, 5, 12), K, cm, rot=Euler((0, 0, yaw)))
        led = 'LED rojo' if nm == 'M1' else ('LED verde' if nm == 'M2' else 'LED blanco')
        box(f'Indicador {nm}', (*P(196), za - 46), (60, 40, 6), led, cm, bev=2, rot=Euler((0, 0, yaw)))
        # --- góndola cilíndrica abombada y motores coaxiales
        lathe(f'Góndola {nm}', ax, ay, [(0, zc - 60), (58, zc - 60), (68, zc - 40), (72, zc), (68, zc + 40), (58, zc + 60), (0, zc + 60)], K, cm, segs=48, angle=60)
        lathe(f'Motor superior {nm}', ax, ay, [(0, zc + 60), (70, zc + 60), (75, zc + 70), (75, zc + 112), (68, zc + 122), (40, zc + 125), (0, zc + 125)], K, cm, segs=48, angle=50)
        lathe(f'Motor inferior {nm}', ax, ay, [(0, zc - 125), (40, zc - 125), (68, zc - 122), (75, zc - 112), (75, zc - 70), (70, zc - 60), (0, zc - 60)], K, cm, segs=48, angle=50)
        for lvl, zr in (('superior', zc + 63), ('superior 2', zc + 107), ('inferior', zc - 71), ('inferior 2', zc - 115)):
            lathe(f'Aro rótulo {lvl} {nm}', ax, ay, [(0, zr), (76.5, zr), (76.5, zr + 8), (0, zr + 8)], 'Rótulo blanco', cm, segs=48)
        # --- abrazaderas de hélice
        f_in = Vector((-math.copysign(1, ax), -math.copysign(1, ay))).normalized()   # diagonal hacia el centro
        if cfg == 'C' and C_FOLD_V2:     # pasadores perpendiculares a la diagonal libre: la lanza sale entre las palas
            ang_u = ang_l = math.atan2(f_in.y, f_in.x) + math.pi / 2
        elif cfg == 'C':
            t = Vector((1, -1)).normalized() if ax * ay > 0 else Vector((1, 1)).normalized()
            ang_u = ang_l = math.atan2(t.y, t.x)
        else:
            ang_u, ang_l = 0.0, math.pi / 2
        stadium(f'Abrazadera superior {nm}', ax, ay, zc + 125, zc + 139, BAR_U, 22, ang_u, K, ch)
        stadium(f'Abrazadera inferior {nm}', ax, ay, zc - 139, zc - 125, BAR_L, 22, ang_l, K, ch)
        lathe(f'Tapa superior {nm}', ax, ay, [(0, zc + 139), (34, zc + 139), (30, zc + 150), (16, zc + 157), (0, zc + 158)], G, ch, segs=32, angle=60)
        lathe(f'Tapa inferior {nm}', ax, ay, [(0, zc - 158), (16, zc - 157), (30, zc - 150), (34, zc - 139), (0, zc - 139)], G, ch, segs=32, angle=60)
        sp = SPIN[nm]
        for lvl, zb, pa0, s in (('superior', zc + 132, ang_u, sp), ('inferior', zc - 132, ang_l, -sp)):
            for k, side in enumerate((1, -1)):
                pa = pa0 + (0 if side > 0 else math.pi)
                px, py = ax + R_PIN * math.cos(pa), ay + R_PIN * math.sin(pa)
                vcyl(f'Pasador {lvl} {nm} {"ab"[k]}', px, py, zb - 10, zb + 10, 20, G, ch, segs=20)
                b = blade(f'Pala {lvl} {nm} {"ab"[k]}', ch, spin=s, L=R_TIP - R_PIN)
                b.location = mm(px, py, zb + (0 if cfg == 'A' else (5 if k else -5)))
                if cfg == 'A':
                    b.rotation_euler = Euler((0, 0, pa))
                elif cfg == 'C' and C_FOLD_V2:
                    if lvl == 'superior':   # planas sobre el costado, paralelas a X, hacia el centro
                        b.rotation_euler = Euler((0, 0, 0.0 if ax < 0 else math.pi))
                    else:                   # colgando junto a la góndola, cuerda tangente
                        b.location = mm(px, py, zb)
                        b.rotation_euler = Euler((0, math.pi / 2, pa))
                else:   # palas plegadas a lo largo del brazo, hacia el cuerpo
                    pitch = math.atan2(hz - za, Vector((hx - ax, hy - ay)).length)
                    b.rotation_euler = Euler((0, -pitch, yaw))
        # --- lanza de rociado y aspersor bajo las góndolas traseras
        if nm in ('M3', 'M4'):
            sy = 1 if ay > 0 else -1
            top = Vector((ax, ay, zc - 158))
            fold = cfg == 'C' and C_FOLD_V2       # lanza articulada recogida hacia dentro
            dv = f_in * 70 if fold else u * 90
            bot = Vector((ax + dv.x, ay + dv.y, zc - (250 if fold else 330)))
            box(f'Articulación de la lanza {nm}', tuple(top + Vector((0, 0, -16))), (40, 40, 30), G, ca, bev=6)
            cyl_between(f'Lanza de rociado {nm}', tuple(top + Vector((0, 0, -25))), tuple(bot + Vector((0, 0, 70))), 32, G, ca, segs=24, bev=3)
            vcyl(f'Aspersor {nm}', bot.x, bot.y, bot.z, bot.z + 80, 70, G, ca, segs=40, bev=8)
            vcyl(f'Motor del aspersor {nm}', bot.x, bot.y, bot.z + 80, bot.z + 100, 50, K, ca, segs=32, bev=3)
            vcyl(f'Disco atomizador {nm}', bot.x, bot.y, bot.z - 14, bot.z - 4, 100, K, ca, segs=48, bev=2)
            vcyl(f'Eje del atomizador {nm}', bot.x, bot.y, bot.z - 4, bot.z, 16, 'Metal motor', ca, segs=16)
            m = Vector((hx, hy, hz)).lerp(Vector((*P(255), za)), 0.5)
            tube_path(f'Manguera {nm}', [(60, sy * 60, 215), (-100, sy * 170, 400), (m.x, m.y, m.z - 34),
                                         (*P(150), za - 40), tuple(top + Vector((u.x * 30, u.y * 30, -30))),
                                         tuple(bot + Vector((u.x * 30, u.y * 30, 90)))], 12, 'Manguera turquesa', ca)

# ------------------------------------------------------------------ medición y exportación
def colls():
    return (PFX + 'fuselaje', PFX + 'depósito', PFX + 'tren', PFX + 'brazos', PFX + 'motores', PFX + 'hélices', PFX + 'aspersión')
def export_objects():
    return [o for cn in colls() if bpy.data.collections.get(cn) for o in bpy.data.collections[cn].objects]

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

def export_glb(path):
    bpy.ops.object.select_all(action='DESELECT')
    objs = export_objects()
    for o in objs:
        o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
                              export_apply=True, export_yup=True)
