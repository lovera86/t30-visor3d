# -*- coding: utf-8 -*-
# T50 con modificaciones: el T50 de serie sin tren de aterrizaje y con soportes portatepes de aluminio.
# Se construye en la misma escena que el de serie, en la colección "T50 con modificaciones",
# desplazado OFFSET_Y en Y. Para medir y exportar se devuelve temporalmente al origen.
import bpy, bmesh, math, json, struct, re
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

exec(open(r"C:\Users\rlove\Desktop\T50_custom\build_t50.py", encoding="utf-8").read())

ROOT = 'T50 con modificaciones'
PFX = 'Mod '
GEAR = False
OFFSET_Y = 4000.0          # mm, a la izquierda del de serie

# --- soportes portatepes
FX, RX = 340.0, -220.0     # patas delanteras y traseras
TY = 300.0                 # vía 600 entre ejes
D = 30.0                   # tubo de aluminio Ø30
Z_SK = 15.0                # eje de patines y travesaños inferiores (apoyo en z = 0)
SK_X = 400.0               # patines de 800
TRAV_X = 180.0             # travesaños que sostienen la bandeja
Z_REAR_BAR = 425.0         # travesaño superior trasero, bajo la placa inferior (z 455)

def colls():
    return (PFX + 'fuselaje', PFX + 'depósito', PFX + 'soportes', PFX + 'carga',
            PFX + 'brazos', PFX + 'motores', PFX + 'hélices', PFX + 'aspersión')

def mod_objects():
    return [o for cn in colls() if bpy.data.collections.get(cn) for o in bpy.data.collections[cn].objects]

def world_verts(o, dg):
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    vs = [o.matrix_world @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    oe.to_mesh_clear()
    return vs, polys

def cover_bottom(x0, x1, ymax):
    dg = bpy.context.evaluated_depsgraph_get()
    vs, _ = world_verts(bpy.data.objects[[o.name for o in bpy.data.collections[PFX + 'fuselaje'].objects
                                          if o.name.startswith('Cubierta frontal')][0]], dg)
    zs = [v.z * 1000 for v in vs if x0 <= v.x * 1000 <= x1 and abs(v.y * 1000) <= ymax]
    return min(zs)

def build_soportes():
    clear_coll(PFX + 'soportes'); c = coll(PFX + 'soportes')
    A, N = 'Aluminio cepillado', 'Goma negra'
    zf_cov = cover_bottom(FX - 25, FX + 25, 110)          # cara inferior de la cubierta frontal
    z_front_bar = zf_cov - 4 - D / 2                       # brida de 4 mm entre tubo y cubierta
    tops = {'delantera': (FX, z_front_bar), 'trasera': (RX, Z_REAR_BAR)}
    for pos, (x, zt) in tops.items():
        nm_bar = 'delantero' if pos == 'delantera' else 'trasero'
        cyl_between(f'Travesaño superior {nm_bar}', (x, -TY, zt), (x, TY, zt), D, A, c, segs=32)
        for side, sy in (('izquierda', 1), ('derecha', -1)):
            vcyl(f'Pata {pos} {side}', x, sy * TY, Z_SK, zt, D, A, c, segs=32)
            box(f'Racor en codo {pos} {side}', (x, sy * TY, zt), (42, 42, 42), N, c, bev=12, segs=3)
            box(f'Racor en T pata {pos} {side}', (x, sy * TY, 15), (46, 42, 30), N, c, bev=6, segs=2)
        # bridas atornilladas: al fuselaje en cada pata (dos por travesaño superior)
        for k, yb in enumerate((-95, 95) if pos == 'delantera' else (-150, 150)):
            if pos == 'delantera':
                z0, z1 = zt, zf_cov + 3
            else:
                z0, z1 = zt, 456.0
            box(f'Brida {pos} {k + 1}', (x, yb, (z0 + z1) / 2), (54, 40, z1 - z0), A, c, bev=3)
            box(f'Abrazadera {pos} {k + 1}', (x, yb, zt), (40, 36, 34), N, c, bev=10, segs=3)
            for bx in (-18, 18):
                vcyl(f'Tornillo brida {pos} {k + 1} {"ab"[bx > 0]}', x + bx, yb, z1 - 1, z1 + 4, 8, 'Metal motor', c, segs=12)
    for side, sy in (('izquierdo', 1), ('derecho', -1)):
        cyl_between(f'Patín {side}', (-SK_X, sy * TY, Z_SK), (SK_X, sy * TY, Z_SK), D, A, c, segs=32)
        for k, x in enumerate((-SK_X, SK_X)):
            cyl_between(f'Tapón patín {side} {k + 1}', (x - (6 if x < 0 else 0), sy * TY, Z_SK), (x + (6 if x > 0 else 0), sy * TY, Z_SK), D, N, c, segs=32, bev=2)
    for nm, sx in (('delantero', 1), ('trasero', -1)):
        cyl_between(f'Travesaño inferior {nm}', (sx * TRAV_X, -TY, Z_SK), (sx * TRAV_X, TY, Z_SK), D, A, c, segs=32)
        for side, sy in (('izquierdo', 1), ('derecho', -1)):
            box(f'Racor en T travesaño {nm} {side}', (sx * TRAV_X, sy * TY, Z_SK), (42, 46, 30), N, c, bev=6, segs=2)
    # Bandeja perforada 530 × 530 × 10 apoyada en los travesaños (cara superior z 40)
    zt0 = Z_SK + D / 2
    tray = box('Bandeja portatepes', (0, 0, zt0 + 5), (530, 530, 10), A, c)
    bm = bmesh.new(); n = 11; pitch = 44
    for i in range(n):
        for j in range(n):
            bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=mm(11), radius2=mm(11), depth=mm(30),
                                  matrix=Matrix.Translation(mm((i - 5) * pitch, (j - 5) * pitch, zt0 + 5)))
    holes = finish('_agujeros', bm, ['Negro satinado'], c, smooth=False)
    m = tray.modifiers.new('Perforado', 'BOOLEAN'); m.object = holes; m.operation = 'DIFFERENCE'
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tray.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    old = tray.data; tray.modifiers.clear(); tray.data = me; bpy.data.meshes.remove(old)
    me.materials.clear(); me.materials.append(get_mat(A))
    bpy.data.objects.remove(holes, do_unlink=True)
    for k, (cx, cy, sx_, sy_) in enumerate([(0, 263.5, 530, 3), (0, -263.5, 530, 3), (263.5, 0, 3, 524), (-263.5, 0, 3, 524)]):
        box(f'Borde de la bandeja {k + 1}', (cx, cy, zt0 + 20), (sx_, sy_, 20), A, c)
    # Radar trasero: sin el travesaño del tren se sube bajo la batería
    box('Soporte del radar trasero', (-395, 0, 440), (70, 60, 12), 'Negro satinado', c, bev=3)
    cyl_between('Radar trasero', (-372, 0, 368), (-420, 0, 368), 140, 'Negro satinado', c, segs=48, bev=6)
    cyl_between('Cara del radar trasero', (-420, 0, 368), (-424, 0, 368), 110, 'Gris oscuro', c, segs=48)
    return c

def build_carga():
    clear_coll(PFX + 'carga'); c = coll(PFX + 'carga')
    z0 = Z_SK + D / 2 + 10                     # cara superior de la bandeja (z 40)
    box('Tepe de sedum (sustrato)', (0, 0, z0 + 30), (500, 500, 60), 'Sustrato del tepe', c, bev=4, segs=2)
    rnd = random.Random(7); bm = bmesh.new()
    for i in range(520):
        x = rnd.uniform(-238, 238); y = rnd.uniform(-238, 238)
        r = rnd.uniform(9, 17); h = rnd.uniform(0.55, 1.0)
        zc = z0 + 60 + r * h * 0.55
        if zc + r * h > z0 + 80: zc = z0 + 80 - r * h
        mtx = Matrix.Translation(mm(x, y, zc)) @ Matrix.Rotation(rnd.uniform(0, 6.28), 4, 'Z') @ Matrix.Diagonal((1, 1, h, 1))
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=mm(r), matrix=mtx)
        mi = rnd.choice((0, 0, 1, 2))
        for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = mi
    finish('Tepe de sedum (plantas)', bm, ['Sedum verde', 'Sedum verde claro', 'Sedum rojizo'], c, angle=80)
    return c

MATS.update({
    'Sustrato del tepe': dict(c=(0.18, 0.10, 0.05), r=0.95),
    'Sedum verde': dict(c=(0.16, 0.38, 0.07), r=0.6),
    'Sedum verde claro': dict(c=(0.40, 0.58, 0.16), r=0.6),
    'Sedum rojizo': dict(c=(0.50, 0.16, 0.10), r=0.6),
})

def export_objects():
    return mod_objects()

def shift(dy_mm):
    for o in mod_objects():
        o.location.y += dy_mm / 1000.0

def build_all(cfg):
    build_fuselaje(); build_deposito(); build_soportes(); build_carga(); build_rotores(cfg)

# ------------------------------------------------------------------ comprobaciones (con el modelo en el origen)
SUPPORT = None
def checks():
    dg = bpy.context.evaluated_depsgraph_get()
    data = {}
    for o in mod_objects():
        vs, ps = world_verts(o, dg)
        if ps:
            data[o.name] = (vs, BVHTree.FromPolygons(vs, ps))
    sup = [o.name for o in bpy.data.collections[PFX + 'soportes'].objects] + [o.name for o in bpy.data.collections[PFX + 'carga'].objects]
    others = [n for n in data if n not in sup]
    hits = []
    for s in sup:
        if s not in data: continue
        for n in others:
            if data[s][1].overlap(data[n][1]):
                hits.append((s, n))
    # holgura sobre el tepe: punto más bajo de lo que queda encima de su planta (±250)
    above = []
    for n in others:
        zs = [v.z * 1000 for v in data[n][0] if abs(v.x * 1000) <= 250 and abs(v.y * 1000) <= 250]
        if zs: above.append((round(min(zs), 1), n))
    above.sort()
    return hits, above[:6]

# ------------------------------------------------------------------ exportación GLB con nombres limpios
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
