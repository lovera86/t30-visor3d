# -*- coding: utf-8 -*-
# T50 con modificaciones, versión 2 "medidas del proyecto":
#   A 2858 × 2685 × 790 · B 2030 × 1866 × 790 · C 1170 × 670 × 857 (mm)
# Brazos alargados, hélices coaxiales de Ø1000 (≈39"), parte alta del depósito 30 mm más baja.
# Se construye junto a los otros dos modelos, en la colección "T50 mod (medidas proyecto)", desplazada Y +8000.
exec(open(r"C:\Users\rlove\Desktop\T50_custom\build_t50_mod.py", encoding="utf-8").read())

ROOT = 'T50 mod (medidas proyecto)'
PFX = 'Mod2 '
OFFSET_Y = 8000.0

R_TIP = 500.0                         # Ø1000
CHORD_S = R_TIP / 687.5               # forma de pala escalada desde la de 54"
BAR_U, BAR_L = 86.0, 90.5             # abrazaderas: fijan el largo y el ancho con palas plegadas (B)
AXF_X = 1429.0 - R_TIP                # 929: eje en X (punta superior a ±1429)
AXF_Y = 1342.5 - R_TIP                # 842,5: eje delantero en Y (punta inferior a ±1342,5)
AXR_Y = AXF_Y - (L1 - L2) / 2         # 810: se conserva la diferencia de batalla delantera/trasera del T50
AXES = {'M1': (AXF_X, -AXF_Y), 'M2': (AXF_X, AXF_Y), 'M3': (-AXF_X, AXR_Y), 'M4': (-AXF_X, -AXR_Y)}
C_HEAD = (585.0 - 76.5, 335.0 - 76.5, 699.0, 699.0, 235.0)   # |x|, |y| cabezas traseras (delante), zc, zc, |y| cabezas delanteras (detrás)   # plegado: cabezas dentro de 1170 × 670, techo 857
C_FOLD_V2 = True                      # palas superiores planas en el costado, inferiores colgando
TANK_DZ = -30.0                       # tapa del depósito a 790

def blade_crossings():
    dg = bpy.context.evaluated_depsgraph_get()
    bl = [o for o in bpy.data.collections[PFX + 'hélices'].objects if o.name.startswith('Pala')]
    trees = {}
    for o in bl:
        vs, ps = world_verts(o, dg); trees[o.name] = BVHTree.FromPolygons(vs, ps)
    out = []
    names = list(trees)
    rot = lambda n: n.split()[2]
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if rot(a) != rot(b) and trees[a].overlap(trees[b]):
                out.append((a, b))
    return out

def cross_check():
    """Choques de brazos/cabezas/palas/aspersores con el cuerpo y entre rotores distintos."""
    import re
    dg = bpy.context.evaluated_depsgraph_get()
    def trees(cn):
        out = {}
        for o in bpy.data.collections[PFX + cn].objects:
            vs, ps = world_verts(o, dg)
            if ps: out[o.name] = BVHTree.FromPolygons(vs, ps)
        return out
    rot = {}; [rot.update(trees(c)) for c in ('motores', 'hélices', 'aspersión', 'brazos')]
    body = {}; [body.update(trees(c)) for c in ('fuselaje', 'depósito', 'soportes', 'carga')]
    hits = []
    for a, ta in rot.items():
        if a.startswith('Manguera'): continue
        for b, tb in body.items():
            if a.startswith(('Brazo', 'Manguito', 'Marca')) and b.startswith(('Bisagra', 'Torre', 'Bastidor')): continue
            if a.startswith(('Rótula', 'Montante')) and b.startswith(('Bisagra', 'Torre', 'Bastidor', 'Tubo transversal')): continue   # la rótula va atornillada al bastidor
            if ta.overlap(tb): hits.append((a, b))
    tag = lambda n: (re.search(r'M\d', n) or [None])[0]
    names = list(rot)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if tag(a) and tag(b) and tag(a) != tag(b) and rot[a].overlap(rot[b]): hits.append((a, b))
    # mismo rotor: palas contra aspersor/lanza
    for a in names:
        if a.startswith('Pala'):
            for b in names:
                if b.startswith(('Aspersor', 'Disco', 'Lanza', 'Motor del aspersor')) and tag(a) == tag(b) and rot[a].overlap(rot[b]):
                    hits.append((a, b))
    return hits
