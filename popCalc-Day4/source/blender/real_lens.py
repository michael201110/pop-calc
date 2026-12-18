"""Rebuild the real Waveshare OV5647 lens stack from popcalc.glb and mount it on the
front face of the CAD pop-up camera cap (for clearer camera shots).

The glTF export merges every camera-carriage material into one graphite material and
stacks the lens elements just behind the opaque cap face, so they are invisible in a
straight render.  This helper duplicates the camera carriage, splits it into loose
parts, picks the 9 real circular optical/barrel parts (from the model geometry, not
new geometry) and moves them 180 degrees onto the cap's front face with lens
materials.  No geometry is authored here: every vertex comes from popcalc.glb.
"""
import math
import bpy
from mathutils import Matrix


def _lin(hexc):
    h = hexc.lstrip("#")
    cs = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in cs)


def _mat(name, hexc, rough=0.3, metal=0.6, coat=0.0, emis_hex=None, emis=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*_lin(hexc), 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat and "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
    if emis > 0:
        if "Emission Color" in b.inputs:
            b.inputs["Emission Color"].default_value = (*_lin(emis_hex or hexc), 1.0)
        if "Emission Strength" in b.inputs:
            b.inputs["Emission Strength"].default_value = emis
    return m


def build_real_lens(cam_obj, exclude_counts=(270, 323, 320), dy=-0.00318, x0=0.0217, z0=0.07765, verbose=True):
    """Return list of new lens-part objects mounted on the front (-Y) face of the camera cap.
    Caller is responsible for moving their location.z with the carriage offset.
    """
    scene = bpy.context.scene
    dup = cam_obj.copy()
    dup.data = cam_obj.data.copy()
    dup.name = "cam_lens_split_tmp"
    scene.collection.objects.link(dup)
    dup.location = cam_obj.location.copy()
    dup.hide_render = False
    for o in scene.objects:
        o.select_set(False)
    dup.select_set(True)
    bpy.context.view_layer.objects.active = dup
    bpy.ops.mesh.separate(type="LOOSE")
    parts = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    kept = []
    for o in parts:
        vs = o.data.vertices
        n = len(vs)
        xs = [v.co.x * 1000 for v in vs]; ys = [v.co.y * 1000 for v in vs]; zs = [v.co.z * 1000 for v in vs]
        x_a, x_b, y_a, y_b, z_a, z_b = min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)
        cx = (x_a + x_b) / 2; cz = (z_a + z_b) / 2
        dx = x_b - x_a; dz = z_b - z_a
        circ = (n > 50 and abs(dx - dz) < 0.45 and 0.9 <= max(dx, dz) <= 8.6 and y_a >= 0.5
                and 17.0 <= cx <= 26.5 and 73.0 <= cz <= 82.5 and n not in exclude_counts)
        if circ:
            kept.append((o, n))
        else:
            bpy.data.objects.remove(o, do_unlink=True)
    M_barrel = _mat("M_Camera_Lens_Barrel", "#26313F", 0.32, 0.70)
    M_ring = _mat("M_Camera_Lens_Ring", "#2A3646", 0.27, 0.72)
    M_glass = _mat("M_Camera_Lens_Glass", "#0A182B", 0.09, 0.20, coat=0.60, emis_hex="#1C4D88", emis=0.25)
    M_pupil = _mat("M_Camera_Lens_Pupil", "#02050A", 0.08, 0.0, coat=0.3)
    # 180 deg about Z around x0, y=0, then shift onto the front face and a tiny bit proud of it.
    M = Matrix.Translation((2.0 * x0, dy, 0.0)) @ Matrix.Rotation(math.pi, 4, "Z")
    lens_objs = []
    for o, n in kept:
        o.data.transform(M)
        o.location = (0.0, 0.0, 0.0)
        o.hide_render = False
        if n in (2602, 352, 2494):
            m = M_barrel
        elif n in (128, 143, 221):
            m = M_ring
        elif n == 309:
            m = M_glass
        else:
            m = M_pupil
        o.data.materials.clear()
        o.data.materials.append(m)
        for p in o.data.polygons:
            p.use_smooth = True
        o.name = "cam_lens_real_%03d" % n
        lens_objs.append(o)
    if verbose:
        print("REAL_LENS parts:", [(o.name, len(o.data.vertices)) for o in lens_objs], flush=True)
    return lens_objs


def set_carousel_offset(cam_obj, lens_objs, off):
    cam_obj.location.z = off
    for o in lens_objs:
        o.location.z = off



