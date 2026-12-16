# Ejecutar en el Blender abierto: construye el T30 de serie (y = -4 m) y el T30 con portatepes (y = -8 m),
# al otro lado de los T50, sin tocar sus colecciones ni sus materiales.  CFG = 'A' | 'B' | 'C'
import bpy, os
T30_DIR = r"C:\Users\rlove\Desktop\T30_custom"
MAT_PREFIX = 'T30 · '
CFG = globals().get('CFG', 'A')
for MODELO, off in (('serie', -4.0), ('mod', -8.0)):
    exec(open(os.path.join(T30_DIR, 'build_t30.py'), encoding='utf-8').read())
    build_all(CFG)
    for o in export_objects():
        o.location.y += off
