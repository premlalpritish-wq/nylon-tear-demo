"""
Idempotent builder for the sheer black nylon tights tear / stretch / ladder / wet demo.
Designed for Blender 5.3.1 (Eevee only, integrated graphics safe).

Prefix convention: all objects, meshes, lights, cameras, materials, and node groups
created by this script begin with "NYLON_". Rerunning deletes and recreates only those.
"""

import math
import bpy
import bmesh
from mathutils import Vector

PREFIX = "NYLON_"
BLEND_OUTPUT_PATH = r"c:\Workspace\Blender scene\nylon_tear_demo.blend"

# Hardware constraints
RENDER_W = 960
RENDER_H = 540
FPS = 24
FRAME_START = 1
FRAME_END = 144  # 6 seconds @ 24 fps
VIEWPORT_SAMPLES = 8
RENDER_SAMPLES = 16


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def cleanup_previous():
    """Remove default Cube, hide default Light, and remove all NYLON_* datablocks."""
    # Remove default Cube if present
    default_cube = bpy.data.objects.get("Cube")
    if default_cube is not None:
        bpy.data.objects.remove(default_cube, do_unlink=True)

    # Hide default Light so only our 2 NYLON_ lights contribute
    default_light = bpy.data.objects.get("Light")
    if default_light is not None and not default_light.name.startswith(PREFIX):
        default_light.hide_viewport = True
        default_light.hide_render = True

    # Remove objects with PREFIX
    for obj in list(bpy.data.objects):
        if obj.name.startswith(PREFIX):
            bpy.data.objects.remove(obj, do_unlink=True)

    # Remove orphan datablocks with PREFIX
    for collection in (
        bpy.data.meshes,
        bpy.data.lights,
        bpy.data.cameras,
        bpy.data.materials,
        bpy.data.node_groups,
        bpy.data.armatures,
    ):
        for datablock in list(collection):
            if datablock.name.startswith(PREFIX):
                collection.remove(datablock, do_unlink=True)

    # Also remove any actions created for NYLON_ objects
    for act in list(bpy.data.actions):
        if act.name.startswith(PREFIX):
            bpy.data.actions.remove(act, do_unlink=True)


def configure_scene_and_eevee(scene):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = RENDER_W
    scene.render.resolution_y = RENDER_H
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END
    scene.render.use_motion_blur = False

    # Color management
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "None"
    except Exception:
        scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    eevee = scene.eevee
    if hasattr(eevee, "use_raytracing"):
        eevee.use_raytracing = False
    if hasattr(eevee, "use_fast_gi"):
        eevee.use_fast_gi = False
    if hasattr(eevee, "use_volumetric_shadows"):
        eevee.use_volumetric_shadows = False
    if hasattr(eevee, "taa_samples"):
        eevee.taa_samples = VIEWPORT_SAMPLES
    if hasattr(eevee, "taa_render_samples"):
        eevee.taa_render_samples = RENDER_SAMPLES
    if hasattr(eevee, "use_shadows"):
        eevee.use_shadows = True
    if hasattr(eevee, "shadow_resolution_scale"):
        eevee.shadow_resolution_scale = 0.25
    if hasattr(eevee, "shadow_ray_count"):
        eevee.shadow_ray_count = 1
    if hasattr(eevee, "shadow_step_count"):
        eevee.shadow_step_count = 4
    if hasattr(eevee, "use_taa_reprojection"):
        eevee.use_taa_reprojection = False

    # Soft neutral studio grey world matching reference video (no volumetrics)
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new(f"{PREFIX}World")
        scene.world = world
    world.use_nodes = True
    w_nodes = world.node_tree.nodes
    w_links = world.node_tree.links
    w_nodes.clear()
    bg = w_nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.11, 0.115, 0.128, 1.0)
    bg.inputs["Strength"].default_value = 0.85
    out = w_nodes.new("ShaderNodeOutputWorld")
    w_links.new(bg.outputs["Background"], out.inputs["Surface"])


# ---------------------------------------------------------------------------
# Stage 1: Stylized Leg Profile, Legs, Skirt, Lights, Camera
# ---------------------------------------------------------------------------

def _catmull_rom(p0, p1, p2, p3, t):
    t2 = t * t
    t3 = t2 * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


# Control points: (z, rx, ry, y_center_offset, x_center_offset)
# Slender graceful anime-stylized legs matching blender reference.mp4 (front = -Y).
LEG_CONTROL_POINTS = [
    (0.000, 0.036, 0.056, -0.022, 0.000),  # flat grounded sole (heel to forefoot)
    (0.018, 0.038, 0.068, -0.030, 0.000),  # rounded forefoot ball & heel pad
    (0.046, 0.033, 0.056, -0.014, 0.000),  # sloping instep / arch
    (0.082, 0.025, 0.036,  0.000, 0.000),  # lower ankle above heel
    (0.118, 0.024, 0.029,  0.004, 0.000),  # slender ankle
    (0.195, 0.031, 0.035,  0.008, 0.000),  # achilles / lower shin
    (0.285, 0.043, 0.047,  0.013, 0.000),  # rising graceful calf curve
    (0.358, 0.047, 0.052,  0.012, 0.000),  # graceful calf peak (+Y back)
    (0.426, 0.040, 0.043,  0.002, 0.000),  # slender below-knee taper
    (0.464, 0.039, 0.042, -0.004, 0.000),  # infrapatellar hollow / tendon
    (0.502, 0.043, 0.049, -0.010, 0.000),  # sculpted knee condyles & patella
    (0.556, 0.047, 0.052, -0.006, 0.000),  # suprapatellar taper
    (0.642, 0.058, 0.062, -0.002, 0.000),  # sleek lower thigh curve
    (0.755, 0.070, 0.074,  0.003, 0.000),  # graceful mid thigh
    (0.875, 0.078, 0.082,  0.005, 0.000),  # soft full upper thigh
    (0.955, 0.081, 0.084,  0.005, 0.000),  # under pleated skirt hem
]


def sample_leg_profile(z_norm):
    """Evaluate smooth (z, rx, ry, yc, xc) for z_norm in [0, 1]."""
    pts = LEG_CONTROL_POINTS
    n = len(pts) - 1
    f = max(0.0, min(1.0, z_norm)) * n
    idx = min(n - 1, int(f))
    t = f - idx
    p0 = pts[max(0, idx - 1)]
    p1 = pts[idx]
    p2 = pts[min(n, idx + 1)]
    p3 = pts[min(n, idx + 2)]
    return tuple(_catmull_rom(p0[k], p1[k], p2[k], p3[k], t) for k in range(5))


def front_surface_point(leg_x_offset, z_target):
    """Find (x, y, z) on the exact front (-Y) surface of a leg for a given world Z."""
    # Search z_norm that matches z_target
    best = None
    for i in range(401):
        zn = i / 400.0
        z, rx, ry, yc, xc = sample_leg_profile(zn)
        diff = abs(z - z_target)
        if best is None or diff < best[0]:
            best = (diff, z, rx, ry, yc, xc)
    _, z, rx, ry, yc, xc = best
    # Front surface is at angle = -pi/2 -> sin = -1, cos = 0
    return Vector((leg_x_offset + xc, yc - ry, z))


def create_leg_mesh(name, x_offset, radial_segs=56, vertical_rings=96, is_right=True):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # outer_sign points laterally outward from body midline
    # Right leg is at -X (outer = -1), Left leg is at +X (outer = +1)
    outer_sign = -1.0 if is_right else 1.0

    rings = []
    for j in range(vertical_rings + 1):
        zn = j / vertical_rings
        z, rx, ry, yc, xc = sample_leg_profile(zn)
        ring_verts = []

        # Anatomical Z envelopes
        thigh_f = math.exp(-((z - 0.72) / 0.14) ** 2)
        quad_front = math.exp(-((z - 0.67) / 0.13) ** 2)
        supra_f = math.exp(-((z - 0.532) / 0.018) ** 2)
        knee_f = math.exp(-((z - 0.502) / 0.032) ** 2)
        parapatella_f = math.exp(-((z - 0.492) / 0.029) ** 2)
        tendon_f = math.exp(-((z - 0.462) / 0.022) ** 2)
        condyle_in_f = math.exp(-((z - 0.505) / 0.036) ** 2)
        calf_in_f = math.exp(-((z - 0.342) / 0.078) ** 2)
        calf_out_f = math.exp(-((z - 0.370) / 0.075) ** 2)
        shin_f = math.exp(-((z - 0.300) / 0.125) ** 2)
        popliteal_f = math.exp(-((z - 0.495) / 0.036) ** 2)
        mall_in_f = math.exp(-((z - 0.118) / 0.016) ** 2)
        mall_out_f = math.exp(-((z - 0.104) / 0.016) ** 2)
        achilles_f = math.exp(-((z - 0.145) / 0.055) ** 2)
        foot_f = math.exp(-((z - 0.022) / 0.028) ** 2)

        # Gentle natural standing S-curve & close thigh-to-ankle sway
        natural_x = outer_sign * (0.008 * math.sin(zn * math.pi) - 0.005 * (1.0 - zn))
        # Subtle ~5 deg natural toe-out near foot fading smoothly above ankle
        foot_yaw = outer_sign * 0.09 * math.exp(-((z - 0.0) / 0.14) ** 2)
        cy_rot = math.cos(foot_yaw)
        sy_rot = math.sin(foot_yaw)

        for i in range(radial_segs):
            # theta = -pi/2 is straight forward (-Y)
            theta = -math.pi * 0.5 + (2.0 * math.pi * i / radial_segs)
            ca = math.cos(theta)
            sa = math.sin(theta)

            frontness = max(0.0, -sa)
            backness = max(0.0, sa)
            lat = max(0.0, ca * outer_sign)   # lateral / outer side
            med = max(0.0, -ca * outer_sign)  # medial / inner side

            # Parapatellar dimples beside the kneecap (gives unmistakable sculpted knee!)
            dimple = math.exp(-((abs(ca) - 0.46) / 0.17) ** 2) * (frontness ** 1.6)
            # Soft gastrocnemius medial/lateral calf head fullness at back
            calf_med = med * backness * calf_in_f
            calf_lat = lat * backness * calf_out_f

            r_x = rx
            r_y = ry

            # Asymmetric thigh: fuller outer sweep & smooth inner thigh curve
            x_push = outer_sign * (0.006 * thigh_f * (lat ** 1.6))
            x_push -= outer_sign * (0.004 * condyle_in_f * (med ** 2.0))
            # Sculpted ankle malleoli (inner bone slightly higher than outer)
            x_push -= outer_sign * (0.0042 * mall_in_f * (med ** 2.5))
            x_push += outer_sign * (0.0038 * mall_out_f * (lat ** 2.5))
            # Lateral/medial calf contour width
            x_push -= outer_sign * (0.0035 * calf_in_f * (med ** 1.5))
            x_push += outer_sign * (0.0030 * calf_out_f * (lat ** 1.5))

            # Front/back sculpting: patella, parapatellar hollows, suprapatellar crease, shin crest, calf heads
            y_push = -0.0092 * knee_f * (frontness ** 3.2)         # soft oval patella cap
            y_push += 0.0062 * parapatella_f * dimple              # clear hollows beside kneecap
            y_push += 0.0028 * supra_f * (frontness ** 2.6)        # subtle suprapatellar tuck
            y_push += 0.0040 * tendon_f * (frontness ** 2.5)       # infrapatellar hollow
            y_push -= 0.0038 * quad_front * (frontness ** 2.2)     # gentle thigh quad curve
            y_push -= 0.0042 * shin_f * (frontness ** 5.0)         # delicate anterior tibial crest
            y_push += 0.0076 * (calf_med * 1.15 + calf_lat * 0.92) # sculpted dual calf heads
            y_push -= 0.0045 * popliteal_f * (backness ** 2.2)     # hollow behind knee
            y_push += 0.0034 * achilles_f * (backness ** 3.5)      # delicate achilles tendon
            # Realistic grounded foot: rounded heel back (+Y) + gentle wide toe box front (-Y)
            heel_f = math.exp(-((z - 0.022) / 0.028) ** 2)
            y_push -= 0.024 * foot_f * (frontness ** 1.7)         # rounded forefoot extension
            y_push += 0.020 * heel_f * (backness ** 1.9)          # rounded heel pad
            # Gentle rounded toe-box (NOT a sharp peg point!)
            if z < 0.055:
                toe_round = 1.0 - 0.04 * (1.0 - z / 0.055) * (frontness ** 3.5)
                r_x *= toe_round

            lx = r_x * ca + x_push
            ly = r_y * sa + y_push
            # Apply subtle natural toe-out yaw around ankle/foot center
            rx_pos = lx * cy_rot - ly * sy_rot
            ry_pos = lx * sy_rot + ly * cy_rot

            x = xc + rx_pos + natural_x
            y = yc + ry_pos
            v = bm.verts.new((x, y, z))
            ring_verts.append(v)
        rings.append((zn, ring_verts))

    for j in range(vertical_rings):
        v0, r0 = rings[j]
        v1, r1 = rings[j + 1]
        for i in range(radial_segs):
            ni = (i + 1) % radial_segs
            u0 = i / radial_segs
            u1 = (i + 1) / radial_segs
            face = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            face.smooth = True
            uvs = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
            for loop, uv in zip(face.loops, uvs):
                loop[uv_layer].uv = uv

    # Cap bottom cleanly
    bottom_center = bm.verts.new((0.0, -0.04, 0.0))
    b_ring = rings[0][1]
    for i in range(radial_segs):
        ni = (i + 1) % radial_segs
        f = bm.faces.new((b_ring[ni], b_ring[i], bottom_center))
        f.smooth = True

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = (x_offset, 0.0, 0.0)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def create_skirt(name="NYLON_Skirt", radial_segs=72, vertical_rings=8):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    z_bot = 0.775
    z_top = 1.045
    rings = []
    num_pleats = 18
    for j in range(vertical_rings + 1):
        t = j / vertical_rings
        z = z_bot + (z_top - z_bot) * t
        # Fitted pleated mini-skirt matching slimmer reference proportions
        rx = 0.228 * (1.0 - t) + 0.148 * t
        ry = 0.132 * (1.0 - t) + 0.096 * t
        ring = []
        for i in range(radial_segs):
            theta = -math.pi * 0.5 + (2.0 * math.pi * i / radial_segs)
            p_wave = math.sin(theta * num_pleats)
            pleat = 0.017 * (1.0 - 0.55 * t) * (p_wave + 0.22 * math.sin(theta * num_pleats * 2.0))
            x = (rx + pleat) * math.cos(theta)
            y = (ry + pleat) * math.sin(theta) + 0.004
            ring.append(bm.verts.new((x, y, z)))
        rings.append((t, ring))

    # Fitted top waistband collar (z=1.045 -> 1.088) closing the top cleanly!
    wb_ring = []
    for i in range(radial_segs):
        theta = -math.pi * 0.5 + (2.0 * math.pi * i / radial_segs)
        x = 0.146 * math.cos(theta)
        y = 0.094 * math.sin(theta) + 0.004
        wb_ring.append(bm.verts.new((x, y, 1.088)))
    rings.append((1.15, wb_ring))

    for j in range(len(rings) - 1):
        v0, r0 = rings[j]
        v1, r1 = rings[j + 1]
        for i in range(radial_segs):
            ni = (i + 1) % radial_segs
            u0 = i / radial_segs
            u1 = (i + 1) / radial_segs
            face = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            face.smooth = True
            for loop, uv in zip(face.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                loop[uv_layer].uv = uv

    # Cap waistband top cleanly so skirt never looks like an open hollow tube
    top_center = bm.verts.new((0.0, 0.004, 1.088))
    t_ring = rings[-1][1]
    for i in range(radial_segs):
        ni = (i + 1) % radial_segs
        f = bm.faces.new((t_ring[i], t_ring[ni], top_center))
        f.smooth = True

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def create_skirt_material():
    mat = bpy.data.materials.new(f"{PREFIX}Skirt_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (700, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (380, 0)
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Sheen Weight"].default_value = 0.04
    bsdf.inputs["Sheen Roughness"].default_value = 0.7

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-600, 0)
    sep = nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-400, 0)
    links.new(tc.outputs["UV"], sep.inputs["Vector"])

    # Horizontal & vertical plaid stripes using Wave textures
    wx = nodes.new("ShaderNodeTexWave")
    wx.location = (-180, 140)
    wx.wave_type = "BANDS"
    wx.bands_direction = "X"
    wx.inputs["Scale"].default_value = 18.0
    wx.inputs["Distortion"].default_value = 0.0
    links.new(tc.outputs["UV"], wx.inputs["Vector"])

    wy = nodes.new("ShaderNodeTexWave")
    wy.location = (-180, -140)
    wy.wave_type = "BANDS"
    wy.bands_direction = "Y"
    wy.inputs["Scale"].default_value = 8.0
    wy.inputs["Distortion"].default_value = 0.0
    links.new(tc.outputs["UV"], wy.inputs["Vector"])

    # Warm brown / maroon / cream tartan plaid matching reference video
    mix1 = mix_rgba_node(nodes, links, wx.outputs["Fac"],
                         (0.055, 0.025, 0.020, 1.0),
                         (0.115, 0.048, 0.038, 1.0))
    mix1.location = (40, 120)

    thin_line = nodes.new("ShaderNodeMapRange")
    thin_line.location = (40, -160)
    thin_line.inputs["From Min"].default_value = 0.84
    thin_line.inputs["From Max"].default_value = 0.96
    links.new(wy.outputs["Fac"], thin_line.inputs["Value"])

    mix2 = mix_rgba_node(nodes, links, thin_line.outputs["Result"],
                         get_rgba_out(mix1),
                         (0.46, 0.36, 0.27, 1.0))
    mix2.location = (200, 40)

    links.new(get_rgba_out(mix2), bsdf.inputs["Base Color"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_lights_and_camera():
    # One key light (warm-neutral) angled to give crisp glossy sheen on wet knee & shin
    key_data = bpy.data.lights.new(f"{PREFIX}KeyLight", type="AREA")
    key_data.energy = 58.0
    key_data.color = (1.0, 0.95, 0.90)
    key_data.shape = "DISK"
    key_data.size = 0.55
    key_data.use_shadow = True
    key_obj = bpy.data.objects.new(f"{PREFIX}KeyLight", key_data)
    key_obj.location = (0.76, -1.18, 0.90)
    _point_at(key_obj, Vector((-0.04, -0.04, 0.46)))
    bpy.context.scene.collection.objects.link(key_obj)

    # One soft cool fill light (shadows off to keep Eevee cheap)
    fill_data = bpy.data.lights.new(f"{PREFIX}FillLight", type="AREA")
    fill_data.energy = 16.0
    fill_data.color = (0.76, 0.85, 1.0)
    fill_data.shape = "DISK"
    fill_data.size = 1.05
    fill_data.use_shadow = False
    fill_obj = bpy.data.objects.new(f"{PREFIX}FillLight", fill_data)
    fill_obj.location = (-0.98, -0.88, 0.62)
    _point_at(fill_obj, Vector((-0.02, -0.02, 0.46)))
    bpy.context.scene.collection.objects.link(fill_obj)

    # Camera framed on legs (plaid skirt hem at top down to ankles/feet)
    cam_data = bpy.data.cameras.new(f"{PREFIX}Camera")
    cam_data.lens = 42.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 20.0
    cam_obj = bpy.data.objects.new(f"{PREFIX}Camera", cam_data)
    cam_obj.location = (0.12, -1.58, 0.50)
    _point_at(cam_obj, Vector((-0.02, -0.02, 0.48)))
    bpy.context.scene.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    return key_obj, fill_obj, cam_obj


def _point_at(obj, target):
    direction = target - obj.location
    rot_quat = direction.to_track_quat("-Z", "Y")
    obj.rotation_euler = rot_quat.to_euler()


# ---------------------------------------------------------------------------
# Shader node helpers (Blender 5.x safe for ShaderNodeMix)
# ---------------------------------------------------------------------------

def _socket_by_type(sockets, sock_type, name):
    for s in sockets:
        if s.name == name and s.type == sock_type:
            return s
    for s in sockets:
        if s.name == name:
            return s
    raise KeyError(f"Socket {name!r} of type {sock_type!r} not found")


def get_rgba_out(mix_node):
    return _socket_by_type(mix_node.outputs, "RGBA", "Result")


def get_float_out(mix_node):
    return _socket_by_type(mix_node.outputs, "VALUE", "Result")


def _connect_or_set(links, sock, val):
    if hasattr(val, "node"):
        links.new(val, sock)
    else:
        sock.default_value = val


def mix_rgba_node(nodes, links, fac, a, b, blend="MIX", clamp_fac=True):
    n = nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    n.blend_type = blend
    n.clamp_factor = clamp_fac
    s_fac = _socket_by_type(n.inputs, "VALUE", "Factor")
    s_a = _socket_by_type(n.inputs, "RGBA", "A")
    s_b = _socket_by_type(n.inputs, "RGBA", "B")
    _connect_or_set(links, s_fac, fac)
    _connect_or_set(links, s_a, a)
    _connect_or_set(links, s_b, b)
    return n


def mix_float_node(nodes, links, fac, a, b, clamp_fac=True):
    n = nodes.new("ShaderNodeMix")
    n.data_type = "FLOAT"
    n.clamp_factor = clamp_fac
    s_fac = _socket_by_type(n.inputs, "VALUE", "Factor")
    s_a = _socket_by_type(n.inputs, "VALUE", "A")
    s_b = _socket_by_type(n.inputs, "VALUE", "B")
    _connect_or_set(links, s_fac, fac)
    _connect_or_set(links, s_a, a)
    _connect_or_set(links, s_b, b)
    return n


def math_node(nodes, links, op, a, b=None, clamp=False, loc=(0, 0)):
    n = nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    n.location = loc
    _connect_or_set(links, n.inputs[0], a)
    if b is not None:
        _connect_or_set(links, n.inputs[1], b)
    return n


def map_range_node(nodes, links, val, fmin, fmax, tmin=0.0, tmax=1.0, clamp=True, loc=(0, 0)):
    n = nodes.new("ShaderNodeMapRange")
    n.clamp = clamp
    n.location = loc
    _connect_or_set(links, n.inputs["Value"], val)
    n.inputs["From Min"].default_value = fmin
    n.inputs["From Max"].default_value = fmax
    n.inputs["To Min"].default_value = tmin
    n.inputs["To Max"].default_value = tmax
    return n


# ---------------------------------------------------------------------------
# Stage 2 & Stage 4: Procedural Sheer Nylon Material with Tear/Stretch/Ladder/Wet
# ---------------------------------------------------------------------------

def create_nylon_material():
    mat = bpy.data.materials.new(f"{PREFIX}Tights_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1800, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1450, 0)
    bsdf.inputs["IOR"].default_value = 1.48
    bsdf.inputs["Specular IOR Level"].default_value = 0.55
    bsdf.inputs["Coat IOR"].default_value = 1.333  # water film
    bsdf.inputs["Coat Roughness"].default_value = 0.045
    bsdf.inputs["Sheen Roughness"].default_value = 0.45
    bsdf.inputs["Sheen Tint"].default_value = (0.35, 0.35, 0.42, 1.0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # ---- Exposed user controls (clearly named at left of node tree) ----
    ctrl_frame = nodes.new("NodeFrame")
    ctrl_frame.label = "NYLON CONTROLS"

    ctrl_tear = nodes.new("ShaderNodeValue")
    ctrl_tear.name = "Tear Amount"
    ctrl_tear.label = "Tear Amount"
    ctrl_tear.outputs[0].default_value = 1.0
    ctrl_tear.location = (-1350, 420)
    ctrl_tear.parent = ctrl_frame

    ctrl_wet = nodes.new("ShaderNodeValue")
    ctrl_wet.name = "Wet Amount"
    ctrl_wet.label = "Wet Amount"
    ctrl_wet.outputs[0].default_value = 1.0
    ctrl_wet.location = (-1350, 260)
    ctrl_wet.parent = ctrl_frame

    ctrl_stretch = nodes.new("ShaderNodeValue")
    ctrl_stretch.name = "Stretch Paleness"
    ctrl_stretch.label = "Stretch Paleness"
    ctrl_stretch.outputs[0].default_value = 1.0
    ctrl_stretch.location = (-1350, 100)
    ctrl_stretch.parent = ctrl_frame

    # ---- Coordinates ----
    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1350, -220)

    # ---- Base sheer nylon mesh pattern (subtle UV knit, low moire) ----
    mesh_u = nodes.new("ShaderNodeTexWave")
    mesh_u.location = (-1060, -180)
    mesh_u.wave_type = "BANDS"
    mesh_u.bands_direction = "X"
    mesh_u.inputs["Scale"].default_value = 85.0
    mesh_u.inputs["Distortion"].default_value = 0.25
    mesh_u.inputs["Detail"].default_value = 1.0
    links.new(tc.outputs["UV"], mesh_u.inputs["Vector"])

    mesh_v = nodes.new("ShaderNodeTexWave")
    mesh_v.location = (-1060, -390)
    mesh_v.wave_type = "BANDS"
    mesh_v.bands_direction = "Y"
    mesh_v.inputs["Scale"].default_value = 110.0
    mesh_v.inputs["Distortion"].default_value = 0.25
    mesh_v.inputs["Detail"].default_value = 1.0
    links.new(tc.outputs["UV"], mesh_v.inputs["Vector"])

    knit_raw = math_node(nodes, links, "MULTIPLY", mesh_u.outputs["Fac"], mesh_v.outputs["Fac"], loc=(-840, -280))
    knit_subtle = map_range_node(nodes, links, knit_raw.outputs["Value"], 0.0, 1.0, 0.88, 1.0, loc=(-660, -280))

    # Macro roughness variation across tights
    macro_noise = nodes.new("ShaderNodeTexNoise")
    macro_noise.location = (-1060, -610)
    macro_noise.inputs["Scale"].default_value = 14.0
    macro_noise.inputs["Detail"].default_value = 3.0
    macro_noise.inputs["Roughness"].default_value = 0.55
    links.new(tc.outputs["Object"], macro_noise.inputs["Vector"])

    # ---- Layer Weight for sheer skin-through-black look ----
    lw = nodes.new("ShaderNodeLayerWeight")
    lw.location = (-1060, 40)
    lw.inputs["Blend"].default_value = 0.36

    # Remap facing for cool silky translucent charcoal-smoke sheer nylon over fair porcelain skin
    nylon_density_base = map_range_node(nodes, links, lw.outputs["Facing"], 0.0, 0.68, 0.60, 0.96, loc=(-820, 40))
    nylon_density_knit = math_node(nodes, links, "MULTIPLY",
                                   nylon_density_base.outputs["Result"],
                                   knit_subtle.outputs["Result"],
                                   clamp=True, loc=(-600, 40))

    skin_color = (0.78, 0.58, 0.50, 1.0)
    skin_color_wet = (0.64, 0.44, 0.37, 1.0)
    nylon_black = (0.032, 0.034, 0.042, 1.0)
    nylon_dark_rim = (0.010, 0.010, 0.014, 1.0)
    stretch_pale_col = (0.50, 0.49, 0.52, 1.0)

    base_sheer_mix = mix_rgba_node(nodes, links, nylon_density_knit.outputs["Value"], skin_color, nylon_black)
    base_sheer_mix.location = (-360, 40)

    # ---- Read persistent attributes painted by Geometry Nodes Simulation Zone ----
    attr_tear = nodes.new("ShaderNodeAttribute")
    attr_tear.attribute_name = "tear"
    attr_tear.location = (-1060, 560)

    attr_ladder = nodes.new("ShaderNodeAttribute")
    attr_ladder.attribute_name = "ladder"
    attr_ladder.location = (-1060, 740)

    attr_wet = nodes.new("ShaderNodeAttribute")
    attr_wet.attribute_name = "wet"
    attr_wet.location = (-1060, -820)

    tear_scaled = math_node(nodes, links, "MULTIPLY", attr_tear.outputs["Fac"], ctrl_tear.outputs[0], loc=(-840, 560))
    wet_scaled = math_node(nodes, links, "MULTIPLY", attr_wet.outputs["Fac"], ctrl_wet.outputs[0], loc=(-840, -820))
    ladder_scaled = math_node(nodes, links, "MULTIPLY", attr_ladder.outputs["Fac"], ctrl_tear.outputs[0], loc=(-840, 740))

    # ---- Irregularity noise for tear & wet edges (never perfect circles) ----
    tear_edge_noise = nodes.new("ShaderNodeTexNoise")
    tear_edge_noise.location = (-1060, 340)
    tear_edge_noise.inputs["Scale"].default_value = 26.0
    tear_edge_noise.inputs["Detail"].default_value = 6.0
    tear_edge_noise.inputs["Roughness"].default_value = 0.68
    links.new(tc.outputs["Object"], tear_edge_noise.inputs["Vector"])

    # Center noise around 0 and modulate tear signal
    tear_noise_centered = map_range_node(nodes, links, tear_edge_noise.outputs["Fac"], 0.25, 0.75, -0.26, 0.26, loc=(-840, 340))
    # Only perturb where tear_scaled > 0 so untouched nylon stays perfectly clean
    tear_active = map_range_node(nodes, links, tear_scaled.outputs["Value"], 0.02, 0.14, 0.0, 1.0, loc=(-660, 440))
    tear_noise_masked = math_node(nodes, links, "MULTIPLY",
                                  tear_noise_centered.outputs["Result"],
                                  tear_active.outputs["Result"], loc=(-500, 360))
    tear_noisy = math_node(nodes, links, "ADD",
                           tear_scaled.outputs["Value"],
                           tear_noise_masked.outputs["Value"],
                           clamp=True, loc=(-320, 490))

    # ---- Tear stages: Stretch pale (low tear) -> Torn dark rim -> Open skin hole (high tear) ----
    # Subtle stretched edge (NO chalky white halo!) + razor-thin dark micro-rim
    stretch_in = map_range_node(nodes, links, tear_noisy.outputs["Value"], 0.28, 0.44, 0.0, 1.0, loc=(-120, 620))
    stretch_out = map_range_node(nodes, links, tear_noisy.outputs["Value"], 0.44, 0.54, 1.0, 0.0, loc=(-120, 460))
    stretch_band = math_node(nodes, links, "MULTIPLY", stretch_in.outputs["Result"], stretch_out.outputs["Result"], clamp=True, loc=(80, 560))
    stretch_mask = math_node(nodes, links, "MULTIPLY", stretch_band.outputs["Value"], ctrl_stretch.outputs[0], clamp=True, loc=(240, 560))

    # Torn razor-thin rim mask right along oval hole edge (0.46..0.52)
    rim_in = map_range_node(nodes, links, tear_noisy.outputs["Value"], 0.45, 0.49, 0.0, 1.0, loc=(-120, 300))
    rim_out = map_range_node(nodes, links, tear_noisy.outputs["Value"], 0.50, 0.54, 1.0, 0.0, loc=(-120, 140))
    rim_mask = math_node(nodes, links, "MULTIPLY", rim_in.outputs["Result"], rim_out.outputs["Result"], clamp=True, loc=(80, 220))

    # Open irregular hole mask (> 0.51)
    hole_mask = map_range_node(nodes, links, tear_noisy.outputs["Value"], 0.48, 0.55, 0.0, 1.0, loc=(80, 40))

    # ---- Vertical ladder runs along V coordinate above & below tear ----
    lad_map = nodes.new("ShaderNodeMapping")
    lad_map.location = (-840, 960)
    lad_map.inputs["Scale"].default_value = (130.0, 3.2, 1.0)
    links.new(tc.outputs["UV"], lad_map.inputs["Vector"])

    lad_noise = nodes.new("ShaderNodeTexNoise")
    lad_noise.location = (-640, 960)
    lad_noise.inputs["Scale"].default_value = 1.6
    lad_noise.inputs["Detail"].default_value = 4.0
    lad_noise.inputs["Roughness"].default_value = 0.65
    links.new(lad_map.outputs["Vector"], lad_noise.inputs["Vector"])

    # Create thin sharp vertical run lines
    lad_lines = map_range_node(nodes, links, lad_noise.outputs["Fac"], 0.48, 0.62, 0.0, 1.0, loc=(-420, 960))
    lad_zone = map_range_node(nodes, links, ladder_scaled.outputs["Value"], 0.05, 0.30, 0.0, 1.0, loc=(-420, 760))
    # Suppress ladders right inside open hole
    not_hole = map_range_node(nodes, links, hole_mask.outputs["Result"], 0.0, 1.0, 1.0, 0.0, loc=(240, 20))
    lad_mask_raw = math_node(nodes, links, "MULTIPLY", lad_lines.outputs["Result"], lad_zone.outputs["Result"], clamp=True, loc=(-200, 860))
    lad_mask = math_node(nodes, links, "MULTIPLY", lad_mask_raw.outputs["Value"], not_hole.outputs["Result"], clamp=True, loc=(400, 820))

    # Fine horizontal rungs along ladder (makes it read as authentic tights ladder)
    rung_wave = nodes.new("ShaderNodeTexWave")
    rung_wave.location = (-640, 1180)
    rung_wave.wave_type = "BANDS"
    rung_wave.bands_direction = "Y"
    rung_wave.inputs["Scale"].default_value = 120.0
    rung_wave.inputs["Distortion"].default_value = 0.15
    links.new(tc.outputs["UV"], rung_wave.inputs["Vector"])
    rung_val = map_range_node(nodes, links, rung_wave.outputs["Fac"], 0.0, 1.0, 0.55, 1.0, loc=(-420, 1180))
    lad_final = math_node(nodes, links, "MULTIPLY", lad_mask.outputs["Value"], rung_val.outputs["Result"], clamp=True, loc=(560, 840))

    # ---- Wetness & procedural downward drip streaks ----
    wet_edge_noise = nodes.new("ShaderNodeTexNoise")
    wet_edge_noise.location = (-1060, -1020)
    wet_edge_noise.inputs["Scale"].default_value = 16.0
    wet_edge_noise.inputs["Detail"].default_value = 5.0
    wet_edge_noise.inputs["Roughness"].default_value = 0.62
    links.new(tc.outputs["Object"], wet_edge_noise.inputs["Vector"])

    wet_noise_centered = map_range_node(nodes, links, wet_edge_noise.outputs["Fac"], 0.25, 0.75, -0.22, 0.22, loc=(-840, -1020))
    wet_active = map_range_node(nodes, links, wet_scaled.outputs["Value"], 0.02, 0.14, 0.0, 1.0, loc=(-660, -900))
    wet_noise_masked = math_node(nodes, links, "MULTIPLY",
                                 wet_noise_centered.outputs["Result"],
                                 wet_active.outputs["Result"], loc=(-480, -980))
    wet_noisy = math_node(nodes, links, "ADD",
                          wet_scaled.outputs["Value"],
                          wet_noise_masked.outputs["Value"],
                          clamp=True, loc=(-300, -860))
    wet_patch = map_range_node(nodes, links, wet_noisy.outputs["Value"], 0.18, 0.52, 0.0, 1.0, loc=(-100, -860))

    # Vertical drip streaks masked by wet region
    drip_map = nodes.new("ShaderNodeMapping")
    drip_map.location = (-840, -1240)
    drip_map.inputs["Scale"].default_value = (44.0, 2.2, 1.0)
    links.new(tc.outputs["UV"], drip_map.inputs["Vector"])

    drip_noise = nodes.new("ShaderNodeTexNoise")
    drip_noise.location = (-640, -1240)
    drip_noise.inputs["Scale"].default_value = 1.8
    drip_noise.inputs["Detail"].default_value = 4.0
    drip_noise.inputs["Roughness"].default_value = 0.6
    links.new(drip_map.outputs["Vector"], drip_noise.inputs["Vector"])

    drip_lines = map_range_node(nodes, links, drip_noise.outputs["Fac"], 0.50, 0.64, 0.0, 1.0, loc=(-420, -1240))
    drip_zone = map_range_node(nodes, links, wet_scaled.outputs["Value"], 0.03, 0.26, 0.0, 1.0, loc=(-420, -1080))
    drip_mask = math_node(nodes, links, "MULTIPLY", drip_lines.outputs["Result"], drip_zone.outputs["Result"], clamp=True, loc=(-180, -1160))

    wet_final = math_node(nodes, links, "MAXIMUM", wet_patch.outputs["Result"], drip_mask.outputs["Value"], clamp=True, loc=(120, -900))

    # ---- Compose Base Color ----
    # 1. Start with sheer black-over-skin
    # 2. Apply wetness darkening & clinging contrast (darker sheer nylon showing richer skin tone slightly)
    wet_cling_density = map_range_node(nodes, links, lw.outputs["Facing"], 0.0, 0.66, 0.88, 0.995, loc=(-360, -600))
    wet_nylon_col = mix_rgba_node(nodes, links, wet_cling_density.outputs["Result"], skin_color_wet, (0.002, 0.002, 0.004, 1.0))
    wet_nylon_col.location = (-100, -560)

    col_wet = mix_rgba_node(nodes, links, wet_final.outputs["Value"],
                            get_rgba_out(base_sheer_mix),
                            get_rgba_out(wet_nylon_col))
    col_wet.location = (220, -180)

    # 3. Apply ladder runs (pale sheer skin-tinted runs)
    ladder_col = (0.30, 0.19, 0.15, 1.0)
    col_ladder = mix_rgba_node(nodes, links, lad_final.outputs["Value"],
                               get_rgba_out(col_wet),
                               ladder_col)
    col_ladder.location = (440, 260)

    # 4. Apply low-tear stretch paleness (modulated by subtle fiber noise)
    stretch_fac = math_node(nodes, links, "MULTIPLY", stretch_mask.outputs["Value"], 0.72, clamp=True, loc=(440, 520))
    col_stretch = mix_rgba_node(nodes, links, stretch_fac.outputs["Value"],
                                get_rgba_out(col_ladder),
                                stretch_pale_col)
    col_stretch.location = (660, 320)

    # 5. Apply dark bunched torn rim
    col_rim = mix_rgba_node(nodes, links, rim_mask.outputs["Value"],
                            get_rgba_out(col_stretch),
                            nylon_dark_rim)
    col_rim.location = (880, 240)

    # 6. Apply open hole -> bare skin (slightly darker if wet skin)
    hole_skin_col = mix_rgba_node(nodes, links, wet_final.outputs["Value"], skin_color, skin_color_wet)
    hole_skin_col.location = (880, 20)
    col_final = mix_rgba_node(nodes, links, hole_mask.outputs["Result"],
                              get_rgba_out(col_rim),
                              get_rgba_out(hole_skin_col))
    col_final.location = (1140, 160)
    links.new(get_rgba_out(col_final), bsdf.inputs["Base Color"])

    # ---- Roughness ----
    base_rough = map_range_node(nodes, links, macro_noise.outputs["Fac"], 0.0, 1.0, 0.34, 0.44, loc=(220, -440))
    rough_stretch = mix_float_node(nodes, links, stretch_mask.outputs["Value"],
                                   base_rough.outputs["Result"], 0.62)
    rough_stretch.location = (480, -440)
    rough_hole = mix_float_node(nodes, links, hole_mask.outputs["Result"],
                                get_float_out(rough_stretch), 0.46)
    rough_hole.location = (720, -440)
    # Wetness makes nylon AND exposed wet skin very glossy
    rough_final = mix_float_node(nodes, links, wet_final.outputs["Value"],
                                 get_float_out(rough_hole), 0.06)
    rough_final.location = (980, -440)
    links.new(get_float_out(rough_final), bsdf.inputs["Roughness"])

    # ---- Clearcoat for wet gleam ----
    coat_weight = math_node(nodes, links, "MULTIPLY", wet_final.outputs["Value"], 0.92, clamp=True, loc=(980, -640))
    links.new(coat_weight.outputs["Value"], bsdf.inputs["Coat Weight"])

    # ---- Sheen (stronger on intact/stretched dry nylon, suppressed on wet/hole) ----
    dry_mask = map_range_node(nodes, links, wet_final.outputs["Value"], 0.0, 1.0, 1.0, 0.15, loc=(720, -240))
    sheen_base = math_node(nodes, links, "MULTIPLY", dry_mask.outputs["Result"], not_hole.outputs["Result"], clamp=True, loc=(940, -240))
    sheen_amt = math_node(nodes, links, "MULTIPLY", sheen_base.outputs["Value"], 0.05, clamp=True, loc=(1140, -240))
    links.new(sheen_amt.outputs["Value"], bsdf.inputs["Sheen Weight"])

    # ---- Subtle Bump: knit weave + raised torn rim + subtle wet drip rim ----
    bump_knit = math_node(nodes, links, "MULTIPLY", knit_subtle.outputs["Result"], not_hole.outputs["Result"], loc=(640, -880))
    bump_knit_s = math_node(nodes, links, "MULTIPLY", bump_knit.outputs["Value"], 0.25, loc=(820, -880))
    bump_rim_s = math_node(nodes, links, "MULTIPLY", rim_mask.outputs["Value"], 0.85, loc=(820, -1040))
    bump_sum = math_node(nodes, links, "ADD", bump_knit_s.outputs["Value"], bump_rim_s.outputs["Value"], loc=(1000, -940))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (1200, -840)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.004
    links.new(bump_sum.outputs["Value"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


# ---------------------------------------------------------------------------
# Stage 3: Brush Path + Geometry Nodes Simulation Zone (Persistent Attributes)
# ---------------------------------------------------------------------------

def create_animated_brush(leg_x_offset):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.045, location=(0, 0, 0))
    brush = bpy.context.active_object
    brush.name = f"{PREFIX}Brush"
    brush.data.name = f"{PREFIX}Brush_Mesh"
    brush.display_type = "WIRE"
    brush.hide_render = True
    brush.hide_select = False

    # Keyframes: (frame, x_offset_from_leg_center, z_height, y_extra_offset_away)
    # y_extra_offset_away > 0 pulls brush forward away from surface so no paint occurs.
    keyframes = [
        (1,   -0.140, 0.56, -0.140),  # start far off knee (undamaged frame 1!)
        (12,  -0.065, 0.53, -0.055),  # approaching knee
        (22,  -0.032, 0.515, 0.004),  # touch front-left of right knee
        (42,   0.000, 0.500, 0.006),  # drag across center of knee
        (60,   0.024, 0.485, 0.004),  # sweep to outer-right edge of knee
        (72,   0.006, 0.455, 0.005),  # start dragging down shin
        (92,  -0.008, 0.390, 0.005),  # mid-upper shin
        (112,  0.004, 0.320, 0.005),  # mid-lower shin
        (126, -0.006, 0.255, 0.004),  # lower shin
        (136, -0.065, 0.230, -0.075), # pull away cleanly
        (144, -0.140, 0.240, -0.145), # end clear of leg (damage persists!)
    ]

    for frame, dx, z, y_push in keyframes:
        surf = front_surface_point(leg_x_offset, z)
        # Note: y_push > 0 pushes slightly inside (-Y is front, so +Y moves closer/into leg)
        brush.location = Vector((surf.x + dx, surf.y + y_push, surf.z))
        brush.keyframe_insert(data_path="location", frame=frame)

    if brush.animation_data and brush.animation_data.action:
        brush.animation_data.action.name = f"{PREFIX}Brush_Action"
        # Blender 5.x action curves may live in layered channels/strips; guard cleanly
        try:
            for fc in brush.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
        except AttributeError:
            pass

    return brush


def _gn_math(nodes, links, op, a, b=None, clamp=False, loc=(0, 0)):
    n = nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    n.location = loc
    _connect_or_set(links, n.inputs[0], a)
    if b is not None:
        _connect_or_set(links, n.inputs[1], b)
    return n


def _gn_vec_math(nodes, links, op, a, b=None, loc=(0, 0)):
    n = nodes.new("ShaderNodeVectorMath")
    n.operation = op
    n.location = loc
    _connect_or_set(links, n.inputs[0], a)
    if b is not None:
        _connect_or_set(links, n.inputs[1], b)
    return n


def _gn_map_range(nodes, links, val, fmin, fmax, tmin=0.0, tmax=1.0, clamp=True, loc=(0, 0)):
    n = nodes.new("ShaderNodeMapRange")
    n.clamp = clamp
    n.location = loc
    _connect_or_set(links, n.inputs["Value"], val)
    n.inputs["From Min"].default_value = fmin
    n.inputs["From Max"].default_value = fmax
    n.inputs["To Min"].default_value = tmin
    n.inputs["To Max"].default_value = tmax
    return n


def _gn_elliptical_falloff(nodes, links, delta_vec, inv_scale, inner_r, outer_r, loc_y=0, label=""):
    """Compute smooth 1->0 falloff from delta_vec scaled by inv_scale."""
    scaled = _gn_vec_math(nodes, links, "MULTIPLY", delta_vec, inv_scale, loc=(-260, loc_y))
    scaled.label = label
    dist = _gn_vec_math(nodes, links, "LENGTH", scaled.outputs["Vector"], loc=(-80, loc_y))
    mr = _gn_map_range(nodes, links, dist.outputs["Value"], inner_r, outer_r, 1.0, 0.0, clamp=True, loc=(100, loc_y))
    return mr.outputs["Result"]


def create_damage_geonodes(target_obj, brush_obj):
    ng = bpy.data.node_groups.new(f"{PREFIX}DamageSim_GN", "GeometryNodeTree")
    nodes = ng.nodes
    links = ng.links

    # Node group interface (Blender 4.0+ / 5.x)
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    g_in = nodes.new("NodeGroupInput")
    g_in.location = (-1150, 0)
    g_out = nodes.new("NodeGroupOutput")
    g_out.location = (1150, 0)

    # Simulation Zone (persists geometry & named attributes across frames!)
    sim_in = nodes.new("GeometryNodeSimulationInput")
    sim_in.location = (-900, 0)
    sim_out = nodes.new("GeometryNodeSimulationOutput")
    sim_out.location = (900, 0)
    sim_in.pair_with_output(sim_out)

    links.new(g_in.outputs["Geometry"], sim_in.inputs["Geometry"])
    links.new(sim_out.outputs["Geometry"], g_out.inputs["Geometry"])

    # Brush position in target object local space (RELATIVE)
    obj_info = nodes.new("GeometryNodeObjectInfo")
    obj_info.location = (-880, -320)
    obj_info.transform_space = "RELATIVE"
    obj_info.inputs["Object"].default_value = brush_obj

    pos = nodes.new("GeometryNodeInputPosition")
    pos.location = (-880, -520)

    delta_raw = _gn_vec_math(nodes, links, "SUBTRACT", pos.outputs["Position"], obj_info.outputs["Location"], loc=(-680, -400))

    # Small organic noise offset on brush coordinates so painted strokes are irregular
    b_noise = nodes.new("ShaderNodeTexNoise")
    b_noise.location = (-680, -640)
    b_noise.inputs["Scale"].default_value = 28.0
    b_noise.inputs["Detail"].default_value = 3.0
    links.new(pos.outputs["Position"], b_noise.inputs["Vector"])

    n_center = _gn_vec_math(nodes, links, "SUBTRACT", b_noise.outputs["Color"], (0.5, 0.5, 0.5), loc=(-500, -640))
    n_amp = _gn_vec_math(nodes, links, "SCALE", n_center.outputs["Vector"], loc=(-340, -640))
    n_amp.inputs["Scale"].default_value = 0.022
    delta_noisy = _gn_vec_math(nodes, links, "ADD", delta_raw.outputs["Vector"], n_amp.outputs["Vector"], loc=(-460, -400))

    # --- Compute brush contributions ---
    # 1. Tear footprint (compact oval, slightly taller vertically for stretched look)
    brush_tear = _gn_elliptical_falloff(
        nodes, links, delta_noisy.outputs["Vector"],
        (1.0 / 0.029, 1.0 / 0.032, 1.0 / 0.040),
        inner_r=0.20, outer_r=1.02, loc_y=260, label="TearShape"
    )

    # 2. Ladder footprint (narrow horizontally, extends far vertically above & below tear!)
    brush_ladder = _gn_elliptical_falloff(
        nodes, links, delta_raw.outputs["Vector"],
        (1.0 / 0.028, 1.0 / 0.042, 1.0 / 0.195),
        inner_r=0.24, outer_r=1.00, loc_y=40, label="LadderShape"
    )

    # 3. Wet footprint (wider & shifted downward in Z for gravity soak/drip origin)
    wet_offset = _gn_vec_math(nodes, links, "ADD", delta_noisy.outputs["Vector"], (0.0, 0.0, 0.050), loc=(-460, -180))
    brush_wet = _gn_elliptical_falloff(
        nodes, links, wet_offset.outputs["Vector"],
        (1.0 / 0.072, 1.0 / 0.068, 1.0 / 0.125),
        inner_r=0.28, outer_r=1.05, loc_y=-180, label="WetShape"
    )

    # --- Read previous frame's persistent attributes ---
    def _read_attr(name, y):
        node = nodes.new("GeometryNodeInputNamedAttribute")
        node.data_type = "FLOAT"
        node.inputs["Name"].default_value = name
        node.location = (-200, y)
        return node.outputs["Attribute"]

    prev_tear = _read_attr("tear", 380)
    prev_ladder = _read_attr("ladder", 160)
    prev_wet = _read_attr("wet", -60)

    # Accumulate persistently with MAXIMUM (damage never heals/resets)
    new_tear = _gn_math(nodes, links, "MAXIMUM", prev_tear, brush_tear, clamp=True, loc=(290, 290))
    new_ladder = _gn_math(nodes, links, "MAXIMUM", prev_ladder, brush_ladder, clamp=True, loc=(290, 70))
    new_wet = _gn_math(nodes, links, "MAXIMUM", prev_wet, brush_wet, clamp=True, loc=(290, -150))

    # --- Store attributes onto POINT domain chained through Geometry ---
    def _store_attr(geom_in, name, val_out, x, y):
        st = nodes.new("GeometryNodeStoreNamedAttribute")
        st.data_type = "FLOAT"
        st.domain = "POINT"
        st.inputs["Name"].default_value = name
        st.location = (x, y)
        links.new(geom_in, st.inputs["Geometry"])
        links.new(val_out, st.inputs["Value"])
        return st.outputs["Geometry"]

    g_after_tear = _store_attr(sim_in.outputs["Geometry"], "tear", new_tear.outputs["Value"], 480, 220)
    g_after_lad = _store_attr(g_after_tear, "ladder", new_ladder.outputs["Value"], 600, 40)
    g_after_wet = _store_attr(g_after_lad, "wet", new_wet.outputs["Value"], 720, -140)

    links.new(g_after_wet, sim_out.inputs["Geometry"])

    mod = target_obj.modifiers.new(name=f"{PREFIX}DamageSim", type="NODES")
    mod.node_group = ng
    return mod


# ---------------------------------------------------------------------------
# Diagnostics & Main Entrypoint
# ---------------------------------------------------------------------------

def count_total_triangles():
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        mesh = eval_obj.to_mesh()
        mesh.calc_loop_triangles()
        total_tris += len(mesh.loop_triangles)
        eval_obj.to_mesh_clear()
    return total_tris


def set_viewport_shading():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                for space in area.spaces:
                    if space.type == "VIEW_3D":
                        space.shading.type = "RENDERED"
                        space.region_3d.view_perspective = "CAMERA"
                        space.overlay.show_overlays = False
                        return


def _smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def create_pelvis_cap(name="NYLON_PelvisCap", radial_segs=32, rings_n=6):
    """Smooth low-poly dark hip/shorty volume tucked inside skirt so no hollow gap shows underneath."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for j in range(rings_n + 1):
        t = j / rings_n
        z = 0.81 + t * 0.22
        rx = 0.132 * (1.0 - 0.12 * (1.0 - t) ** 2)
        ry = 0.088 * (1.0 - 0.14 * (1.0 - t) ** 2)
        ring = []
        for i in range(radial_segs):
            th = (2.0 * math.pi * i) / radial_segs
            ring.append(bm.verts.new((rx * math.cos(th), ry * math.sin(th) + 0.004, z)))
        rings.append(ring)
    for j in range(rings_n):
        r0, r1 = rings[j], rings[j + 1]
        for i in range(radial_segs):
            ni = (i + 1) % radial_segs
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            f.smooth = True
    bot_c = bm.verts.new((0.0, 0.004, 0.79))
    for i in range(radial_segs):
        ni = (i + 1) % radial_segs
        f = bm.faces.new((rings[0][ni], rings[0][i], bot_c))
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def create_armature_and_bind(leg_r, leg_l, skirt, pelvis_cap=None, hip_x=0.068):
    """Create clean 7-bone armature (Pelvis, Thigh/Shin/Foot R & L) with smooth Hermite weights."""
    arm_data = bpy.data.armatures.new(f"{PREFIX}Rig_Data")
    arm_obj = bpy.data.objects.new(f"{PREFIX}Rig", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)

    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    eb = arm_data.edit_bones
    pelvis = eb.new("Pelvis")
    pelvis.head = (0.0, 0.0, 0.94)
    pelvis.tail = (0.0, 0.0, 1.06)

    for suffix, sign in (("R", -1.0), ("L", 1.0)):
        hx = sign * hip_x
        thigh = eb.new(f"Thigh.{suffix}")
        thigh.head = (hx, 0.0, 0.94)
        thigh.tail = (hx, 0.0, 0.50)
        thigh.parent = pelvis

        shin = eb.new(f"Shin.{suffix}")
        shin.head = (hx, 0.0, 0.50)
        shin.tail = (hx, 0.0, 0.11)
        shin.parent = thigh
        shin.use_connect = True

        foot = eb.new(f"Foot.{suffix}")
        foot.head = (hx, 0.0, 0.11)
        foot.tail = (hx, -0.09, 0.02)
        foot.parent = shin
        foot.use_connect = True

    bpy.ops.object.mode_set(mode="OBJECT")

    # Assign smooth Hermite vertex weights to each leg
    for leg_obj, suffix in ((leg_r, "R"), (leg_l, "L")):
        g_pelvis = leg_obj.vertex_groups.new(name="Pelvis")
        g_thigh = leg_obj.vertex_groups.new(name=f"Thigh.{suffix}")
        g_shin = leg_obj.vertex_groups.new(name=f"Shin.{suffix}")
        g_foot = leg_obj.vertex_groups.new(name=f"Foot.{suffix}")

        for v in leg_obj.data.vertices:
            z = v.co.z
            w_pelvis = _smoothstep(0.88, 0.96, z) * 0.35
            w_foot = 1.0 - _smoothstep(0.072, 0.148, z)
            knee_blend = _smoothstep(0.435, 0.565, z)  # 0 below knee -> 1 above knee
            rem = max(0.0, 1.0 - w_pelvis - w_foot)
            w_thigh = rem * knee_blend
            w_shin = rem * (1.0 - knee_blend)

            if w_pelvis > 1e-4:
                g_pelvis.add([v.index], w_pelvis, "REPLACE")
            if w_thigh > 1e-4:
                g_thigh.add([v.index], w_thigh, "REPLACE")
            if w_shin > 1e-4:
                g_shin.add([v.index], w_shin, "REPLACE")
            if w_foot > 1e-4:
                g_foot.add([v.index], w_foot, "REPLACE")

        leg_obj.parent = arm_obj
        mod = leg_obj.modifiers.new(name=f"{PREFIX}Armature", type="ARMATURE")
        mod.object = arm_obj

    # Weight skirt 100% to Pelvis so hips & skirt sway smoothly together
    g_sp = skirt.vertex_groups.new(name="Pelvis")
    g_sp.add([v.index for v in skirt.data.vertices], 1.0, "REPLACE")
    skirt.parent = arm_obj
    smod = skirt.modifiers.new(name=f"{PREFIX}Armature", type="ARMATURE")
    smod.object = arm_obj

    if pelvis_cap is not None:
        g_pc = pelvis_cap.vertex_groups.new(name="Pelvis")
        g_pc.add([v.index for v in pelvis_cap.data.vertices], 1.0, "REPLACE")
        pelvis_cap.parent = arm_obj
        pmod = pelvis_cap.modifiers.new(name=f"{PREFIX}Armature", type="ARMATURE")
        pmod.object = arm_obj

    return arm_obj


def build():
    cleanup_previous()
    scene = bpy.context.scene
    configure_scene_and_eevee(scene)

    # Stage 1: slender anime-stylized sculpted legs, fitted 18-pleat tartan skirt, pelvis cap, 7-bone rig
    hip_x = 0.068
    leg_r = create_leg_mesh(f"{PREFIX}Leg_Right", x_offset=-hip_x, radial_segs=56, vertical_rings=96, is_right=True)
    leg_l = create_leg_mesh(f"{PREFIX}Leg_Left", x_offset=hip_x, radial_segs=56, vertical_rings=96, is_right=False)
    skirt = create_skirt(f"{PREFIX}Skirt", radial_segs=72, vertical_rings=8)
    pelvis_cap = create_pelvis_cap(f"{PREFIX}PelvisCap", radial_segs=32, rings_n=6)

    skirt_mat = create_skirt_material()
    skirt.data.materials.append(skirt_mat)

    create_armature_and_bind(leg_r, leg_l, skirt, pelvis_cap=pelvis_cap, hip_x=hip_x)
    create_lights_and_camera()

    # Stage 2 & 4: procedural sheer black nylon material
    nylon_mat = create_nylon_material()
    leg_r.data.materials.append(nylon_mat)
    leg_l.data.materials.append(nylon_mat)

    # Stage 3: persistent damage brush + Geometry Nodes Simulation Zone on hero right leg
    brush = create_animated_brush(leg_x_offset=-hip_x)
    create_damage_geonodes(leg_r, brush)

    # Set to frame 1 and evaluate
    scene.frame_set(FRAME_START)
    bpy.context.view_layer.update()

    # Diagnostics
    tris = count_total_triangles()
    eevee = scene.eevee
    print("=== NYLON TEAR DEMO BUILT ===")
    print(f"Blender version: {bpy.app.version_string}")
    print(f"Engine: {scene.render.engine}")
    print(f"Raytracing: {getattr(eevee, 'use_raytracing', 'N/A')}")
    print(f"Volumetric shadows: {getattr(eevee, 'use_volumetric_shadows', 'N/A')}")
    print(f"Motion blur: {scene.render.use_motion_blur}")
    print(f"Samples viewport/render: {eevee.taa_samples} / {eevee.taa_render_samples}")
    print(f"Resolution: {scene.render.resolution_x}x{scene.render.resolution_y} @ {scene.render.resolution_percentage}%")
    print(f"Shadow res scale: {getattr(eevee, 'shadow_resolution_scale', 'N/A')}")
    print(f"Frame range: {scene.frame_start}-{scene.frame_end} @ {scene.render.fps} fps")
    print(f"Total rendered triangles: {tris} (limit: 25000)")

    # Quick persistence verification by stepping 1 -> 144 sequentially
    def attr_stats(obj, name):
        dg = bpy.context.evaluated_depsgraph_get()
        ev = obj.evaluated_get(dg)
        m = ev.to_mesh()
        if name not in m.attributes:
            ev.to_mesh_clear()
            return (0.0, 0)
        vals = [d.value for d in m.attributes[name].data]
        ev.to_mesh_clear()
        mx = max(vals) if vals else 0.0
        nz = sum(1 for v in vals if v > 0.05)
        return (round(mx, 3), nz)

    print("Frame 1 stats   | tear:", attr_stats(leg_r, "tear"),
          "ladder:", attr_stats(leg_r, "ladder"),
          "wet:", attr_stats(leg_r, "wet"))
    for f in range(FRAME_START + 1, 73):
        scene.frame_set(f)
    print("Frame 72 stats  | tear:", attr_stats(leg_r, "tear"),
          "ladder:", attr_stats(leg_r, "ladder"),
          "wet:", attr_stats(leg_r, "wet"))
    for f in range(73, FRAME_END + 1):
        scene.frame_set(f)
    print("Frame 144 stats | tear:", attr_stats(leg_r, "tear"),
          "ladder:", attr_stats(leg_r, "ladder"),
          "wet:", attr_stats(leg_r, "wet"))

    # Reset back to frame 1 so viewport starts clean
    scene.frame_set(FRAME_START)
    set_viewport_shading()

    # Save blend file
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUTPUT_PATH)
    print(f"Saved: {BLEND_OUTPUT_PATH}")


if __name__ == "__main__":
    build()
