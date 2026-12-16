import bpy, os, sys, math, json
from mathutils import Vector
MODELO = sys.argv[-2]; OUT = sys.argv[-1]; T30_DIR = '/home/user/t30'
os.makedirs(OUT, exist_ok=True)
exec(open(os.path.join(T30_DIR, 'build_t30.py'), encoding='utf-8').read())
exec(open(os.path.join(T30_DIR, 'texturizar.py'), encoding='utf-8').read())
TEX_DIR = '/home/user/t30/tex'
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 32; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1600, 1100
sc.render.film_transparent = False
w = bpy.data.worlds.new('Mundo'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.82, 0.84, 0.87, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9
cam = bpy.data.objects.new('Cámara', bpy.data.cameras.new('Cámara')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'
d = Vector((1, -1.15, 0.85)).normalized() * 12
cam.location = d + Vector((0, 0, 0.35)); cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
sun = bpy.data.objects.new('Sol', bpy.data.lights.new('Sol', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.5; sun.rotation_euler = (math.radians(40), math.radians(15), math.radians(30))
bpy.ops.mesh.primitive_plane_add(size=30); suelo = bpy.context.object; suelo.name = '_suelo'
suelo.is_shadow_catcher = True
res = {}
pre = 'T30_serie' if MODELO == 'serie' else 'T30_mod'
for cfg, scale in (('B', 2.7), ('C', 1.7), ('A', 3.8)):
    build_all(cfg)
    texturizar(export_objects())
    lo, hi = envelope(); res[cfg] = [round(v, 1) for v in hi - lo]
    p = os.path.join(OUT, f'{pre}_config_{cfg}.glb')
    export_glb_tex(p); clean_glb_names(p)
    res[cfg].append(round(os.path.getsize(p) / 1e6, 2))
    cam.data.ortho_scale = scale
    sc.render.filepath = os.path.join(OUT, f'{pre}_config_{cfg}_isometrico.png')
    if '--render' in sys.argv: bpy.ops.render.render(write_still=True)
print('RES', json.dumps(res))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f'{pre}.blend'))
