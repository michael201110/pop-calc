"""Blender/Eevee main renders for pop!calc Day 4 (updated revision).

Renders (transparent, 1080x1920):
  cad_extended.png / cad_retracted.png    actual CAD body, camera carriage extended/retracted
  screen_cad_closeup.png                  orthographic close-up of actual CAD display
  screen_mock_closeup.png                 orthographic close-up of the plain calculator mock-up
  mockup_stage1.png / mockup_stage2.png   generic earlier-step mock-up (with/without camera)
  quads.json                              screen corner pixel coordinates used by day4_comp.py

The camera lens on the CAD carriage and mock-up is the REAL Waveshare OV5647 lens stack
extracted from popcalc.glb (see real_lens.py).
"""
import bpy, math, json, os, time, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from real_lens import build_real_lens, set_carousel_offset
ROOT = os.path.dirname(os.path.dirname(HERE))
REND = os.path.join(ROOT, "source", "renders")
os.makedirs(REND, exist_ok=True)
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x = 1080; sc.render.resolution_y = 1920; sc.render.resolution_percentage = 100


def hexlin(h):
    h = h.lstrip('#'); cs = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in cs)


def mat(name, hexcol, rough=0.5, metal=0.0, spec=0.5, emis=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*hexlin(hexcol), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = spec
    if emis > 0:
        if 'Emission Color' in b.inputs: b.inputs['Emission Color'].default_value = (*hexlin(hexcol), 1)
        if 'Emission Strength' in b.inputs: b.inputs['Emission Strength'].default_value = emis
    return m


# world / render settings
sc.world = bpy.data.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.012, 0.022, 0.05, 1); bg.inputs[1].default_value = 0.32
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 32
sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.compression = 25
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = 0.05

# main camera
cd = bpy.data.cameras.new('CamMain'); cd.lens = 52; cam = bpy.data.objects.new('CamMain', cd); sc.collection.objects.link(cam)
tgt = bpy.data.objects.new('TgtMain', None); sc.collection.objects.link(tgt); tgt.location = (0, -0.004, 0.0)
con = cam.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
cam.location = (0.12, -0.40, 0.22)


def add_area(name, loc, energy, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.size = size; ld.color = color
    ob = bpy.data.objects.new(name, ld); ob.location = loc; sc.collection.objects.link(ob)
    d = Vector((0, -0.005, 0.01)) - Vector(loc); ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return ob


add_area('Key', (-0.18, -0.35, 0.28), 1.8, 0.35, (0.92, 0.96, 1))
add_area('Fill', (0.25, -0.22, 0.10), 0.7, 0.30, (0.60, 0.75, 1))
add_area('Rim', (0.05, 0.12, 0.30), 1.6, 0.25, (0.50, 0.90, 1))

# actual CAD assembly
bpy.ops.import_scene.gltf(filepath=r'D:\GitHub\pop-calc\firmware\model3d\popcalc.glb')
cad_objs = [o for o in sc.objects if o.type == 'MESH']
cad_by = {o.name: o for o in cad_objs}
cam_moving_cad = cad_by['cam_moving']
lens_cad = build_real_lens(cam_moving_cad)
cad_objs = cad_objs + lens_cad
set_carousel_offset(cam_moving_cad, lens_cad, 0.008)
print('CAD imported + real lens mounted', len(cad_objs), round(time.time() - t0, 1), flush=True)


def screen_quad(half_w, zc, half_h, y):
    pts = [(-half_w, zc + half_h), (half_w, zc + half_h), (half_w, zc - half_h), (-half_w, zc - half_h)]
    out = []
    for x, z in pts:
        co = world_to_camera_view(sc, cam, Vector((x, y, z)))
        out.append([round(co.x * 1080, 2), round((1 - co.y) * 1920, 2)])
    return out


quad_cad = screen_quad(0.03264, 0.05101, 0.01836, -0.00864)
print('quad_cad', quad_cad, flush=True)

# CAD main renders
sc.camera = cam
set_carousel_offset(cam_moving_cad, lens_cad, 0.008)
sc.render.filepath = os.path.join(REND, 'cad_extended.png'); bpy.ops.render.render(write_still=True)
set_carousel_offset(cam_moving_cad, lens_cad, 0.0)
sc.render.filepath = os.path.join(REND, 'cad_retracted.png'); bpy.ops.render.render(write_still=True)
set_carousel_offset(cam_moving_cad, lens_cad, 0.008)
print('CAD main rendered', round(time.time() - t0, 1), flush=True)


def ortho_cam_for(name, w_m, rect=(90, 560, 990, 1066.25)):
    ppm = (rect[2] - rect[0]) / w_m
    cd = bpy.data.cameras.new(name); cd.type = 'ORTHO'; cd.ortho_scale = 1920.0 / ppm; cd.clip_start = 0.01; cd.clip_end = 5.0
    c = bpy.data.objects.new(name, cd); sc.collection.objects.link(c)
    cy = rect[1] + (rect[3] - rect[1]) / 2
    return c, ppm


# CAD close-up
ccad, ppm_cad = ortho_cam_for('CamCadClose', 0.06528)
sc.camera = ccad
sc.render.filepath = os.path.join(REND, 'screen_cad_closeup.png'); bpy.ops.render.render(write_still=True)
sc.camera = cam
print('CAD closeup rendered', round(time.time() - t0, 1), flush=True)

# ---------------- generic mock-up ----------------
mock_col = bpy.data.collections.new('Mockup'); sc.collection.children.link(mock_col)


def move_to_mock(o):
    for c in list(o.users_collection): c.objects.unlink(o)
    mock_col.objects.link(o); return o


body_mat = mat('M_Mock_Body', '#72808E', 0.52, 0.0, 0.45)
key_mat = mat('M_Mock_Key', '#D8DDE1', 0.40, 0.0, 0.45)
keyeq_mat = mat('M_Mock_KeyEq', '#A9BAC8', 0.38, 0.0, 0.45)
bezel_mat = mat('M_Mock_Bezel', '#242C35', 0.30, 0.0, 0.35)
lcd_mat = mat('M_Mock_LCD', '#4A5A55', 0.25, 0.0, 0.30)
leg_mat = mat('M_Mock_Legend', '#33404C', 0.5)
solar_mat = mat('M_Mock_Solar', '#101923', 0.18, 0.0, 0.6)


def add_rounded_box(name, dims, loc, width, segs, material, col=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.dimensions = dims[:]
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    b = o.modifiers.new('Bevel', 'BEVEL'); b.width = width; b.segments = segs; b.limit_method = 'ANGLE'
    bpy.ops.object.modifier_apply(modifier=b.name)
    w = o.modifiers.new('WN', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 60
    bpy.ops.object.modifier_apply(modifier=w.name)
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.append(material)
    if col: move_to_mock(o)
    return o


add_rounded_box('mock_body', (0.0906, 0.0139, 0.1677), (0, -0.00195, 0), 0.0052, 6, body_mat, mock_col)
add_rounded_box('mock_bezel', (0.058, 0.0014, 0.034), (0, -0.00925, 0.0573), 0.0030, 4, bezel_mat, mock_col)
add_rounded_box('mock_lcd', (0.048, 0.0004, 0.027), (0, -0.0100, 0.0573), 0.0006, 2, lcd_mat, mock_col)
add_rounded_box('mock_solar', (0.018, 0.0005, 0.0035), (0.0275, -0.00915, 0.0776), 0.0008, 2, solar_mat, mock_col)
font_leg = bpy.data.fonts.load(r'C:\Windows\Fonts\segoeuib.ttf')


def add_text(name, txt, loc, size, material, col=None):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = txt; cu.font = font_leg; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = 0.0
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (math.radians(90), 0, 0); cu.materials.append(material)
    if col: move_to_mock(o)
    return o


cols = [-0.033, -0.0165, 0.0, 0.0165, 0.033]
rows = [0.0283, 0.0138, -0.0007, -0.0152, -0.0297, -0.0442, -0.0587, -0.0732]
labels = [['sin', 'cos', 'tan', 'log', 'ln'], ['(', ')', 'x²', '√', 'x^y'], ['7', '8', '9', 'DEL', 'AC'], ['4', '5', '6', '×', '÷'],
          ['1', '2', '3', '+', '−'], ['0', '.', 'EXP', 'Ans', '='], ['STO', 'RCL', 'π', 'e', '%'], ['SHIFT', 'ALPHA', 'MODE', 'CLR', 'OFF']]
for ri, z in enumerate(rows):
    for ci, x in enumerate(cols):
        lab = labels[ri][ci]; is_top = ri == 0
        w = 0.0128 if is_top else 0.0139; h = 0.0074 if is_top else 0.0088
        m = keyeq_mat if lab == '=' else key_mat
        add_rounded_box(f'mock_key_{ri}_{ci}', (w, 0.0038, h), (x, -0.0104, z), 0.0034, 4, m, mock_col)
        sz = 0.0031 if len(lab) <= 3 else (0.0024 if len(lab) == 4 else 0.0020)
        add_text(f'mock_leg_{ri}_{ci}', lab, (x, -0.01242, z), sz, leg_mat, mock_col)
print('mock built', round(time.time() - t0, 1), flush=True)

# mock-up camera = duplicate of CAD moving camera + real lens stack
mock_cam = cam_moving_cad.copy(); mock_cam.data = cam_moving_cad.data.copy(); mock_cam.name = 'mock_cam_ext'; mock_col.objects.link(mock_cam); mock_cam.location = (0, 0, 0.008); mock_cam.hide_render = True
mock_lens = []
for o in lens_cad:
    d = o.copy(); d.data = o.data.copy(); d.name = 'mock_' + o.name; mock_col.objects.link(d); d.location = (0, 0, 0.008); d.hide_render = True; mock_lens.append(d)


def set_cad_visible(v):
    for o in cad_objs: o.hide_render = not v


def set_mock_visible(v):
    mock_col.hide_render = not v


set_cad_visible(False); set_mock_visible(True); mock_cam.hide_render = True
for o in mock_lens: o.hide_render = True
sc.camera = cam
sc.render.filepath = os.path.join(REND, 'mockup_stage1.png'); bpy.ops.render.render(write_still=True)
mock_cam.hide_render = False
for o in mock_lens: o.hide_render = False
sc.render.filepath = os.path.join(REND, 'mockup_stage2.png'); bpy.ops.render.render(write_still=True)
print('mock renders done', round(time.time() - t0, 1), flush=True)
cmock, ppm_mock = ortho_cam_for('CamMockClose', 0.048)
sc.camera = cmock
sc.render.filepath = os.path.join(REND, 'screen_mock_closeup.png'); bpy.ops.render.render(write_still=True)
sc.camera = cam
quad_mock = screen_quad(0.024, 0.0573, 0.0135, -0.01022)
print('quad_mock', quad_mock, flush=True)
json.dump({'main_shift': [125, -150], 'cad_main_screen_quad': quad_cad, 'mock_main_screen_quad': quad_mock,
           'closeup_rect': [90, 560, 990, 1066.25], 'mock_screen_close_mm': [48, 27], 'cad_screen_close_mm': [65.28, 36.72]},
          open(os.path.join(REND, 'quads.json'), 'w'), indent=1)
print('DONE', round(time.time() - t0, 1), flush=True)
