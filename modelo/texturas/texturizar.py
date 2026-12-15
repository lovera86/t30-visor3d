# -*- coding: utf-8 -*-
# Texturas de imagen para los T50 (serie, mod y mod39). Se ejecuta DESPUÉS de construir un modelo:
#   texturizar(objetos)  -> UV por proyección de caja/cilindro + materiales con imagen (color, normal, ORM)
# Las imágenes salen de generar_texturas.py (carpeta texturas/). Los nodos siguen el esquema que el
# exportador glTF de Blender reconoce: imagen -> Base Color, imagen (Non-Color) -> Normal Map,
# imagen ORM (Non-Color) -> Separate Color: G -> Roughness, B -> Metallic.
import bpy, bmesh, math, os
from mathutils import Vector

TEX_DIR = r"C:\Users\rlove\Desktop\T50_custom\texturas"

# material -> (color, normal, orm, intensidad normal, tesela en mm)
TEXMAT = {
    'Fibra de carbono':   ('carbono_color.jpg', 'carbono_normal.jpg', 'carbono_orm.jpg', 0.6, 110),
    'Gris claro mate':    (None, 'plastico_normal.jpg', 'plastico_gris_claro_orm.jpg', 0.15, 160),
    'Gris oscuro':        (None, 'plastico_normal.jpg', 'plastico_gris_oscuro_orm.jpg', 0.15, 160),
    'Negro satinado':     (None, 'plastico_normal.jpg', 'plastico_negro_orm.jpg', 0.12, 160),
    'Amarillo señal':     (None, 'plastico_normal.jpg', 'plastico_rotulo_orm.jpg', 0.12, 160),
    'Naranja puntas hélice': (None, 'plastico_normal.jpg', 'plastico_rotulo_orm.jpg', 0.12, 160),
    'Goma negra':         (None, 'goma_normal.jpg', 'plastico_goma_orm.jpg', 0.6, 120),
    'Aluminio cepillado': ('aluminio_color.jpg', 'cepillado_normal.jpg', 'aluminio_orm.jpg', 0.4, 300),
    'Metal motor':        (None, 'cepillado_normal.jpg', 'motor_orm.jpg', 0.4, 200),
    'Blanco hueso':       ('deposito_color.jpg', 'deposito_normal.jpg', 'deposito_orm.jpg', 0.2, None),   # UV propia del tanque
    'Rótulo blanco':      ('aro_rotulo_color.jpg', 'plastico_normal.jpg', 'plastico_rotulo_orm.jpg', 0.2, None),  # UV cilíndrica
    'Sustrato del tepe':  ('sustrato_color.jpg', 'sustrato_normal.jpg', None, 0.8, 250),
    'Sedum verde':        (None, 'sedum_normal.jpg', None, 0.5, 120),
    'Sedum verde claro':  (None, 'sedum_normal.jpg', None, 0.5, 120),
    'Sedum rojizo':       (None, 'sedum_normal.jpg', None, 0.5, 120),
    'Soporte AGRAS':      ('soporte_agras_color.jpg', 'plastico_normal.jpg', 'plastico_gris_claro_orm.jpg', 0.15, None),  # UV por cara
}

def img(name, data):
    im = bpy.data.images.get(name)
    if im is None:
        im = bpy.data.images.load(os.path.join(TEX_DIR, name), check_existing=True)
    im.colorspace_settings.name = 'sRGB' if data else 'Non-Color'
    return im

def setup_material(mname):
    mat = bpy.data.materials.get(mname)
    if mat is None: return None
    col, nrm, orm, ns, _ = TEXMAT[mname]
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type not in ('BSDF_PRINCIPLED', 'OUTPUT_MATERIAL'):
            nt.nodes.remove(n)
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'; uv.location = (-900, 0)
    def tex(fname, data, y):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(fname, data); t.location = (-600, y)
        nt.links.new(uv.outputs['UV'], t.inputs['Vector']); return t
    if col:
        nt.links.new(tex(col, True, 300).outputs['Color'], b.inputs['Base Color'])
    if nrm:
        t = tex(nrm, False, -300)
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.location = (-250, -300); nm.uv_map = 'UVMap'
        nm.inputs['Strength'].default_value = ns
        nt.links.new(t.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    if orm:
        t = tex(orm, False, 0)
        sp = nt.nodes.new('ShaderNodeSeparateColor'); sp.location = (-250, 0)
        nt.links.new(t.outputs['Color'], sp.inputs['Color'])
        nt.links.new(sp.outputs['Green'], b.inputs['Roughness'])
        nt.links.new(sp.outputs['Blue'], b.inputs['Metallic'])
    return mat

def soporte_material():
    src = bpy.data.materials['Gris claro mate']
    m = bpy.data.materials.get('Soporte AGRAS') or src.copy()
    m.name = 'Soporte AGRAS'
    return m

# ------------------------------------------------------------------ proyecciones UV (coordenadas locales en mm)
def _uvlayer(bm):
    return bm.loops.layers.uv.get('UVMap') or bm.loops.layers.uv.new('UVMap')

def uv_box(bm, sc, tile):
    lay = _uvlayer(bm)
    for f in bm.faces:
        n = f.normal; a = max(range(3), key=lambda i: abs(n[i]))
        i, j = [(1, 2), (0, 2), (0, 1)][a]
        for l in f.loops:
            p = l.vert.co
            l[lay].uv = (p[i] * sc[i] * 1000 / tile, p[j] * sc[j] * 1000 / tile)

def uv_ring(bm):
    """Aro rótulo: U = ángulo alrededor del eje (3 rótulos por vuelta en la imagen), V = altura del aro."""
    lay = _uvlayer(bm)
    vs = [v.co for v in bm.verts]
    c = sum(vs, Vector()) / len(vs); z0 = min(v.z for v in vs); z1 = max(v.z for v in vs)
    for f in bm.faces:
        side = abs(f.normal.z) < 0.5
        fu = [(math.atan2(l.vert.co.y - c.y, l.vert.co.x - c.x) / (2 * math.pi)) % 1.0 for l in f.loops]
        if max(fu) - min(fu) > 0.5: fu = [u if u > 0.5 else u + 1 for u in fu]
        for l, u in zip(f.loops, fu):
            v = (l.vert.co.z - z0) / max(z1 - z0, 1e-6) if side else 0.04
            l[lay].uv = (u, 0.08 + 0.84 * v if side else v)

def uv_tank(bm):
    """Tanque: costados (±Y) con la escala de nivel; frente/fondo y techo en zonas sin marcas."""
    lay = _uvlayer(bm)
    vs = [v.co for v in bm.verts]
    lo = Vector([min(v[k] for v in vs) for k in range(3)]); hi = Vector([max(v[k] for v in vs) for k in range(3)])
    d = hi - lo
    for f in bm.faces:
        n = f.normal; a = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            p = l.vert.co; rx, ry, rz = [(p[k] - lo[k]) / max(d[k], 1e-6) for k in range(3)]
            if a == 1:   # costados: marcas hacia la parte trasera del tanque
                u = 1 - rx if n.y > 0 else rx
                l[lay].uv = (0.05 + 0.9 * u, rz)
            elif a == 0:
                l[lay].uv = (0.05 + 0.55 * ry, rz)
            else:
                l[lay].uv = (0.05 + 0.55 * rx, 0.05 + 0.1 * ry)

def uv_faces_full(bm):
    """Cada cara ocupa la imagen entera (rótulo AGRAS en los soportes de motor)."""
    lay = _uvlayer(bm)
    for f in bm.faces:
        n = f.normal; a = max(range(3), key=lambda i: abs(n[i]))
        i, j = [(1, 2), (0, 2), (0, 1)][a]
        if a == 2: i, j = 0, 1
        us = [l.vert.co[i] for l in f.loops]; ws = [l.vert.co[j] for l in f.loops]
        u0, u1, w0, w1 = min(us), max(us), min(ws), max(ws)
        for l in f.loops:
            uu = (l.vert.co[i] - u0) / max(u1 - u0, 1e-6); ww = (l.vert.co[j] - w0) / max(w1 - w0, 1e-6)
            if (a == 0 and n.x < 0) or (a == 1 and n.y > 0): uu = 1 - uu
            l[lay].uv = (uu, ww)

def texturizar(objs):
    sop = soporte_material()
    for mname in TEXMAT: setup_material(mname)
    for o in objs:
        if o.type != 'MESH' or not o.data.materials: continue
        if o.name.startswith('Soporte del motor'):
            o.data.materials[0] = sop
        mats = [m.name if m else '' for m in o.data.materials]
        bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
        sc = o.matrix_world.to_scale()
        if 'Rótulo blanco' in mats and o.name.startswith('Aro rótulo'):
            uv_ring(bm)
        elif 'Blanco hueso' in mats:
            uv_tank(bm)
        elif 'Soporte AGRAS' in mats:
            uv_faces_full(bm)
        else:
            tile = next((TEXMAT[m][4] for m in mats if m in TEXMAT and TEXMAT[m][4]), 160)
            uv_box(bm, sc, tile)
        bm.to_mesh(o.data); bm.free()
        uvs = o.data.uv_layers
        if 'UVMap' in uvs: uvs.active = uvs['UVMap']

def export_glb_tex(path):
    bpy.ops.object.select_all(action='DESELECT')
    objs = export_objects()
    for o in objs:
        o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
                              export_apply=True, export_yup=True,
                              export_image_format='JPEG', export_jpeg_quality=85)
