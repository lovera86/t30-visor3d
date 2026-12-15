# -*- coding: utf-8 -*-
# Reconstruye los tres modelos, les pone texturas, mide, exporta GLB (JPEG dentro) y renderiza.
# Uso dentro de Blender: MODELO = 'serie' | 'mod' | 'mod39'; exec(open(este_fichero).read())
import bpy, os
TDIR = r"C:\Users\rlove\Desktop\T50_custom"
CFG = {
    'serie': dict(script='build_t50.py', root='T50 de serie', out=TDIR, pre='T50_serie', off=0.0),
    'mod':   dict(script='build_t50_mod.py', root='T50 con modificaciones', out=TDIR, pre='T50_mod', off=4000.0),
    'mod39': dict(script='build_t50_mod_v2.py', root='T50 mod (medidas proyecto)', out=os.path.join(TDIR, 'mod39'), pre='T50_mod39', off=8000.0),
}[MODELO]
exec(open(os.path.join(TDIR, CFG['script']), encoding='utf-8').read())
exec(open(os.path.join(TDIR, 'texturizar.py'), encoding='utf-8').read())
REN = os.path.join(TDIR, 'renders_texturas'); os.makedirs(REN, exist_ok=True)

def build_model(cfg):
    if MODELO == 'serie':
        build_fuselaje(); build_deposito(); build_tren(); build_rotores(cfg)
    else:
        build_all(cfg)
    texturizar(export_objects())

def run():
    sc = bpy.context.scene
    roots = ('T50 de serie', 'T50 con modificaciones', 'T50 mod (medidas proyecto)')
    for r in roots:
        bpy.data.collections[r].hide_render = r != CFG['root']
    res = {}
    if CFG['off'] and MODELO != 'serie':
        shift(-CFG['off'])          # se construye y mide en el origen
    for cfg, scale in (('B', 2.6), ('C', 1.9), ('A', 3.9)):
        build_model(cfg)
        lo, hi = envelope(); res[cfg] = [round(v, 1) for v in hi - lo] + [round(lo.z, 1)]
        p = os.path.join(CFG['out'], f"{CFG['pre']}_config_{cfg}.glb")
        export_glb_tex(p)
        if MODELO != 'serie': clean_glb_names(p)
        res[cfg].append(round(os.path.getsize(p) / 1e6, 2))
        sc.camera.data.ortho_scale = scale
        sc.render.filepath = os.path.join(REN, f"{CFG['pre']}_config_{cfg}_isometrico.png")
        bpy.ops.render.render(write_still=True)
    if CFG['off'] and MODELO != 'serie':
        shift(CFG['off'])
    for r in roots:
        bpy.data.collections[r].hide_render = False
    return res
