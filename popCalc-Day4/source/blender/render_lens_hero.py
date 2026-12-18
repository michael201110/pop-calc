"""Render the Day 4 lens hero shot from the actual CAD camera carriage + real camera lens.

54 frames, 1080x1920 RGBA: the popped camera carriage rises 8 mm at frame 2..34 and holds.
Camera lens: real Waveshare OV5647 lens stack from popcalc.glb (see real_lens.py).
Run with `-- test` to render only frame 34 into the renders/lens_hero folder for checking.
"""
import bpy, math, os, json, time, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from real_lens import build_real_lens, set_carousel_offset
ROOT = os.path.dirname(os.path.dirname(HERE))
REND = os.path.join(ROOT, "source", "renders")
OUT = os.path.join(REND, "lens_hero"); os.makedirs(OUT, exist_ok=True)
TEST = "--" in sys.argv and "test" in sys.argv
N = 54
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.resolution_x = 1080; sc.render.resolution_y = 1920; sc.render.resolution_percentage = 100
bpy.ops.import_scene.gltf(filepath=r'D:\GitHub\pop-calc\firmware\model3d\popcalc.glb')
sc.world = bpy.data.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.012, 0.022, 0.05, 1); bg.inputs[1].default_value = 0.34
sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 24
sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.compression = 25
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = 0.12
keep = {'cam_moving', 'enclosure', 'display', 'display_surround'}
for o in list(sc.objects):
    if o.type == 'MESH' and o.name not in keep:
        o.hide_render = True
cm = bpy.data.objects['cam_moving']
lens_objs = build_real_lens(cm)


def area(name, loc, energy, size, color=(1, 1, 1), tgt=(0.0217, -0.004, 0.085)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.size = size; ld.color = color
    ob = bpy.data.objects.new(name, ld); ob.location = loc; sc.collection.objects.link(ob)
    d = Vector(tgt) - Vector(loc); ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return ob


area('Key', (-0.11, -0.15, 0.24), 1.55, 0.28, (0.93, 0.97, 1))
area('Fill', (0.18, -0.09, 0.16), 0.62, 0.25, (0.58, 0.75, 1))
area('Rim', (0.05, 0.10, 0.24), 1.25, 0.22, (0.55, 0.90, 1))
cd = bpy.data.cameras.new('LensCam'); cd.lens = 95; cd.clip_start = 0.002; cd.clip_end = 5
cam = bpy.data.objects.new('LensCam', cd); sc.collection.objects.link(cam); sc.camera = cam
tg = bpy.data.objects.new('LensTgt', None); sc.collection.objects.link(tg); tg.location = (0.0217, -0.0025, 0.0850)
con = cam.constraints.new('TRACK_TO'); con.target = tg; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
cam.location = (0.026, -0.066, 0.112)
cx, zc, r = 0.0217, 0.07765, 0.0040
quads = []
frames = [34] if TEST else range(N)
for f in frames:
    if f <= 2:
        s = 0.0
    elif f >= 34:
        s = 1.0
    else:
        u = (f - 2) / 34.0
        s = 1 - (1 - u) ** 2.4
    off = 0.0004 + (0.008 - 0.0004) * s
    set_carousel_offset(cm, lens_objs, off)
    u2 = min(1.0, f / (N - 1))
    cd.lens = 95.0 + 5.0 * (1 - (1 - u2) ** 2)
    bpy.context.view_layer.update()
    yy = -0.00475

    def pr(x, z):
        co = world_to_camera_view(sc, cam, Vector((x, yy, z + off)))
        return [round(co.x * 1080, 2), round((1 - co.y) * 1920, 2)]

    quads.append({'f': f, 'z': round(off, 5), 'lens_mm': round(cd.lens, 2),
                  'center': pr(cx, zc), 'lens_quad': [pr(cx - r, zc + r), pr(cx + r, zc + r), pr(cx + r, zc - r), pr(cx - r, zc - r)]})
    sc.render.filepath = os.path.join(OUT, f'{f:04d}.png')
    bpy.ops.render.render(write_still=True)
    if f % 5 == 0 or TEST:
        print('frame', f, 'elapsed', round(time.time() - t0, 1), flush=True)
if not TEST:
    json.dump(quads, open(os.path.join(REND, 'lens_quads.json'), 'w'), indent=1)
    print('LENS_DONE', round(time.time() - t0, 1), flush=True)
