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

