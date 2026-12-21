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
        eevee.use_shadows = False
    if hasattr(eevee, "shadow_resolution_scale"):
        eevee.shadow_resolution_scale = 0.25
    if hasattr(eevee, "shadow_ray_count"):
        eevee.shadow_ray_count = 1
    if hasattr(eevee, "shadow_step_count"):
        eevee.shadow_step_count = 4
    if hasattr(eevee, "use_taa_reprojection"):
        eevee.use_taa_reprojection = False

    # Soft mid-dark neutral slate studio backdrop gradient matching reference.mp4 (no volumetrics)
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new(f"{PREFIX}World")
        scene.world = world
    world.use_nodes = True
    w_nodes = world.node_tree.nodes
    w_links = world.node_tree.links
    w_nodes.clear()

    w_tc = w_nodes.new("ShaderNodeTexCoord")
    w_tc.location = (-860, 120)
    w_sub = w_nodes.new("ShaderNodeVectorMath")
    w_sub.operation = "SUBTRACT"
    w_sub.location = (-660, 120)
    w_sub.inputs[1].default_value = (0.50, 0.62, 0.0)
    w_links.new(w_tc.outputs["Window"], w_sub.inputs[0])

    w_mul = w_nodes.new("ShaderNodeVectorMath")
    w_mul.operation = "MULTIPLY"
    w_mul.location = (-480, 120)
    w_mul.inputs[1].default_value = (1.15, 1.05, 0.0)
    w_links.new(w_sub.outputs["Vector"], w_mul.inputs[0])

    w_len = w_nodes.new("ShaderNodeVectorMath")
    w_len.operation = "LENGTH"
    w_len.location = (-300, 120)
    w_links.new(w_mul.outputs["Vector"], w_len.inputs[0])

    w_mr = w_nodes.new("ShaderNodeMapRange")
    w_mr.location = (-120, 120)
    w_mr.interpolation_type = "SMOOTHSTEP"
    w_mr.clamp = True
    w_mr.inputs["From Min"].default_value = 0.0
    w_mr.inputs["From Max"].default_value = 0.85
    w_mr.inputs["To Min"].default_value = 0.0
    w_mr.inputs["To Max"].default_value = 1.0
    w_links.new(w_len.outputs["Value"], w_mr.inputs["Value"])

    # Slightly brighter slate behind thighs/skirt, calming darker toward bottom/corners
    w_mix_col = mix_rgba_node(
        w_nodes, w_links, w_mr.outputs["Result"],
        (0.108, 0.111, 0.123, 1.0),
        (0.056, 0.058, 0.068, 1.0),
    )
    w_mix_col.location = (80, 120)

    bg_cam = w_nodes.new("ShaderNodeBackground")
    bg_cam.location = (300, 140)
    bg_cam.inputs["Strength"].default_value = 0.90
    w_links.new(get_rgba_out(w_mix_col), bg_cam.inputs["Color"])

    # Separate subtle neutral studio ambient bounce so blacks stay rich & sculptural
    bg_amb = w_nodes.new("ShaderNodeBackground")
    bg_amb.location = (300, -60)
    bg_amb.inputs["Color"].default_value = (0.072, 0.075, 0.084, 1.0)
    bg_amb.inputs["Strength"].default_value = 0.48

    lp = w_nodes.new("ShaderNodeLightPath")
    lp.location = (300, 320)
    w_mix_sh = w_nodes.new("ShaderNodeMixShader")
    w_mix_sh.location = (520, 80)
    w_links.new(lp.outputs["Is Camera Ray"], w_mix_sh.inputs["Fac"])
    w_links.new(bg_amb.outputs["Background"], w_mix_sh.inputs[1])
    w_links.new(bg_cam.outputs["Background"], w_mix_sh.inputs[2])

    out = w_nodes.new("ShaderNodeOutputWorld")
    out.location = (720, 80)
    w_links.new(w_mix_sh.outputs["Shader"], out.inputs["Surface"])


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
    out.location = (1180, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (860, 0)
    bsdf.inputs["Roughness"].default_value = 0.84
    bsdf.inputs["Specular IOR Level"].default_value = 0.15
    bsdf.inputs["Sheen Weight"].default_value = 0.08
    bsdf.inputs["Sheen Roughness"].default_value = 0.68
    bsdf.inputs["Sheen Tint"].default_value = (0.72, 0.56, 0.46, 1.0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1040, 0)
    sep = nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-840, 0)
    links.new(tc.outputs["UV"], sep.inputs["Vector"])

    # Square tartan repeat: skirt circumference (~0.98m) / height (~0.27m) ~= 3.63
    # 14 integer repeats around U = zero seam at front (-Y); 3.8 repeats vertically
    u_mul = math_node(nodes, links, "MULTIPLY", sep.outputs["X"], 14.0, loc=(-640, 180))
    v_mul = math_node(nodes, links, "MULTIPLY", sep.outputs["Y"], 3.8, loc=(-640, -180))
    u_tile = math_node(nodes, links, "FRACT", u_mul.outputs["Value"], loc=(-460, 180))
    v_tile = math_node(nodes, links, "FRACT", v_mul.outputs["Value"], loc=(-460, -180))

    def _stripe(tile_out, center, half_w, feather, x, y):
        d = math_node(nodes, links, "SUBTRACT", tile_out, center, loc=(x, y))
        ad = math_node(nodes, links, "ABSOLUTE", d.outputs["Value"], loc=(x + 150, y))
        mr = map_range_node(nodes, links, ad.outputs["Value"],
                            half_w + feather, max(0.0, half_w - feather),
                            0.0, 1.0, clamp=True, loc=(x + 300, y))
        return mr.outputs["Result"]

    # Broad intersecting woven bands (both U and V)
    broad_u = _stripe(u_tile.outputs["Value"], 0.25, 0.20, 0.015, -240, 380)
    broad_v = _stripe(v_tile.outputs["Value"], 0.25, 0.20, 0.015, -240, 220)
    broad_sum = math_node(nodes, links, "ADD", broad_u, broad_v, loc=(220, 300))
    broad_fac = math_node(nodes, links, "MULTIPLY", broad_sum.outputs["Value"], 0.5, clamp=True, loc=(380, 300))

    # Rich dark espresso / chestnut / warm umber tartan base (calibrated for AgX)
    col_espresso = (0.008, 0.004, 0.0035, 1.0)
    col_chestnut = (0.023, 0.010, 0.0075, 1.0)
    col_umber = (0.044, 0.019, 0.014, 1.0)
    col_terracotta = (0.072, 0.020, 0.014, 1.0)
    col_tan = (0.095, 0.062, 0.044, 1.0)
    col_cream = (0.145, 0.102, 0.076, 1.0)

    # First stop: dark espresso (0) -> chestnut (0.5); second stop: chestnut (0.5) -> warm umber (1.0)
    broad_lo = map_range_node(nodes, links, broad_fac.outputs["Value"], 0.0, 0.5, 0.0, 1.0, loc=(520, 340))
    broad_hi = map_range_node(nodes, links, broad_fac.outputs["Value"], 0.5, 1.0, 0.0, 1.0, loc=(520, 160))
    base_mid = mix_rgba_node(nodes, links, broad_lo.outputs["Result"], col_espresso, col_chestnut)
    base_mid.location = (220, 40)
    base_tartan = mix_rgba_node(nodes, links, broad_hi.outputs["Result"], get_rgba_out(base_mid), col_umber)
    base_tartan.location = (380, 40)

    # Subtle terracotta/burgundy accent stripes flanking 0.75 in both U and V
    t_u1 = _stripe(u_tile.outputs["Value"], 0.67, 0.022, 0.009, -240, 20)
    t_u2 = _stripe(u_tile.outputs["Value"], 0.83, 0.022, 0.009, -240, -120)
    t_v1 = _stripe(v_tile.outputs["Value"], 0.67, 0.022, 0.009, -240, -260)
    t_v2 = _stripe(v_tile.outputs["Value"], 0.83, 0.022, 0.009, -240, -400)
    tu = math_node(nodes, links, "MAXIMUM", t_u1, t_u2, clamp=True, loc=(220, -140))
    tv = math_node(nodes, links, "MAXIMUM", t_v1, t_v2, clamp=True, loc=(220, -300))
    terra_mask = math_node(nodes, links, "MAXIMUM", tu.outputs["Value"], tv.outputs["Value"], clamp=True, loc=(380, -220))
    terra_w = math_node(nodes, links, "MULTIPLY", terra_mask.outputs["Value"], 0.65, clamp=True, loc=(520, -220))

    mix_terra = mix_rgba_node(nodes, links, terra_w.outputs["Value"], get_rgba_out(base_tartan), col_terracotta)
    mix_terra.location = (540, 40)

    # Subtle secondary warm tan pinstripe centered inside the chestnut band (0.25)
    tan_u = _stripe(u_tile.outputs["Value"], 0.25, 0.013, 0.006, -240, -560)
    tan_v = _stripe(v_tile.outputs["Value"], 0.25, 0.013, 0.006, -240, -700)
    tan_mask = math_node(nodes, links, "MAXIMUM", tan_u, tan_v, clamp=True, loc=(220, -620))
    tan_w = math_node(nodes, links, "MULTIPLY", tan_mask.outputs["Value"], 0.78, clamp=True, loc=(380, -620))

    mix_tan = mix_rgba_node(nodes, links, tan_w.outputs["Value"], get_rgba_out(mix_terra), col_tan)
    mix_tan.location = (660, 40)

    # Crisp muted cream overcheck line centered inside the dark espresso band (0.75)
    cr_u = _stripe(u_tile.outputs["Value"], 0.75, 0.016, 0.006, -240, -860)
    cr_v = _stripe(v_tile.outputs["Value"], 0.75, 0.016, 0.006, -240, -1000)
    cr_mask = math_node(nodes, links, "MAXIMUM", cr_u, cr_v, clamp=True, loc=(220, -920))

    mix_cream = mix_rgba_node(nodes, links, cr_mask.outputs["Value"], get_rgba_out(mix_tan), col_cream)
    mix_cream.location = (740, 40)

    # Subtle fine woven wool-blend micro-variation on roughness (no moire)
    weave_noise = nodes.new("ShaderNodeTexNoise")
    weave_noise.location = (220, -1120)
    weave_noise.inputs["Scale"].default_value = 140.0
    weave_noise.inputs["Detail"].default_value = 2.0
    links.new(tc.outputs["UV"], weave_noise.inputs["Vector"])
    skirt_rough = map_range_node(nodes, links, weave_noise.outputs["Fac"], 0.25, 0.75, 0.76, 0.86, loc=(520, -1120))

    links.new(get_rgba_out(mix_cream), bsdf.inputs["Base Color"])
    links.new(skirt_rough.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_lights_and_camera():
    # Broad warm-neutral 3/4 studio softbox key light: wide silky highlight wrap, zero flicker
    # (Shadows off avoids an intermittent Blender 5.3.1 headless Eevee AREA-light shadow dropout;
    # soft skirt-to-thigh hem occlusion is already baked smoothly in NYLON_Tights_Mat.)
    key_data = bpy.data.lights.new(f"{PREFIX}KeyLight", type="AREA")
    key_data.energy = 118.0
    key_data.color = (1.0, 0.96, 0.92)
    key_data.shape = "RECTANGLE"
    key_data.size = 1.90
    key_data.size_y = 2.40
    key_data.use_shadow = False
    key_obj = bpy.data.objects.new(f"{PREFIX}KeyLight", key_data)
    key_obj.location = (0.98, -1.62, 1.32)
    _point_at(key_obj, Vector((-0.02, -0.02, 0.50)))
    bpy.context.scene.collection.objects.link(key_obj)

    # Broad soft cool-neutral opposite fill softbox (shadows off for cheap, clean sculptural fill)
    fill_data = bpy.data.lights.new(f"{PREFIX}FillLight", type="AREA")
    fill_data.energy = 42.0
    fill_data.color = (0.86, 0.91, 1.0)
    fill_data.shape = "RECTANGLE"
    fill_data.size = 2.20
    fill_data.size_y = 2.40
    fill_data.use_shadow = False
    fill_obj = bpy.data.objects.new(f"{PREFIX}FillLight", fill_data)
    fill_obj.location = (-1.38, -1.32, 0.78)
    _point_at(fill_obj, Vector((0.0, 0.0, 0.50)))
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
    bsdf.inputs["Specular IOR Level"].default_value = 0.30
    bsdf.inputs["Coat IOR"].default_value = 1.333  # water film
    bsdf.inputs["Coat Roughness"].default_value = 0.058  # crisp liquid sheen on rivulets/beads only
    bsdf.inputs["Sheen Roughness"].default_value = 0.48
    bsdf.inputs["Sheen Tint"].default_value = (0.34, 0.35, 0.42, 1.0)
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

    # ---- Base sheer nylon mesh pattern (delicate UV silk-knit, zero moire) ----
    mesh_u = nodes.new("ShaderNodeTexWave")
    mesh_u.location = (-1060, -180)
    mesh_u.wave_type = "BANDS"
    mesh_u.bands_direction = "X"
    mesh_u.inputs["Scale"].default_value = 110.0
    mesh_u.inputs["Distortion"].default_value = 0.15
    mesh_u.inputs["Detail"].default_value = 1.0
    links.new(tc.outputs["UV"], mesh_u.inputs["Vector"])

    mesh_v = nodes.new("ShaderNodeTexWave")
    mesh_v.location = (-1060, -390)
    mesh_v.wave_type = "BANDS"
    mesh_v.bands_direction = "Y"
    mesh_v.inputs["Scale"].default_value = 145.0
    mesh_v.inputs["Distortion"].default_value = 0.15
    mesh_v.inputs["Detail"].default_value = 1.0
    links.new(tc.outputs["UV"], mesh_v.inputs["Vector"])

    knit_raw = math_node(nodes, links, "MULTIPLY", mesh_u.outputs["Fac"], mesh_v.outputs["Fac"], loc=(-840, -280))
    knit_subtle = map_range_node(nodes, links, knit_raw.outputs["Value"], 0.0, 1.0, 0.97, 1.0, loc=(-660, -280))

    # Macro roughness variation across tights + subtle vertical stretch ribbon noise
    macro_noise = nodes.new("ShaderNodeTexNoise")
    macro_noise.location = (-1060, -610)
    macro_noise.inputs["Scale"].default_value = 14.0
    macro_noise.inputs["Detail"].default_value = 3.0
    macro_noise.inputs["Roughness"].default_value = 0.55
    links.new(tc.outputs["Object"], macro_noise.inputs["Vector"])

    # ---- UV anatomical coordinates for rosy knee blush & under-skirt hem shadow ----
    uv_sep = nodes.new("ShaderNodeSeparateXYZ")
    uv_sep.location = (-1350, -40)
    links.new(tc.outputs["UV"], uv_sep.inputs["Vector"])

    # Frontness: C-infinity smooth across U=0/1 front seam (-Y = 1.0, sides = 0.5, back = 0.0)
    u_angle = math_node(nodes, links, "MULTIPLY", uv_sep.outputs["X"], 2.0 * math.pi, loc=(-1180, -40))
    u_cos = math_node(nodes, links, "COSINE", u_angle.outputs["Value"], loc=(-1020, -40))
    front_knee = map_range_node(nodes, links, u_cos.outputs["Value"], 0.25, 1.0, 0.0, 1.0, loc=(-860, -40))

    # Patella sits at index 10/15 = v 0.667; subtle warm blush peaks slightly on front kneecap
    knee_dv = math_node(nodes, links, "SUBTRACT", uv_sep.outputs["Y"], 0.664, loc=(-1180, -140))
    knee_dist = math_node(nodes, links, "ABSOLUTE", knee_dv.outputs["Value"], loc=(-1020, -140))
    knee_v_mask = map_range_node(nodes, links, knee_dist.outputs["Value"], 0.105, 0.004, 0.0, 1.0, loc=(-860, -140))
    knee_blush_mask = math_node(nodes, links, "MULTIPLY", knee_v_mask.outputs["Result"], front_knee.outputs["Result"], clamp=True, loc=(-700, -120))
    knee_blush_soft = math_node(nodes, links, "MULTIPLY", knee_blush_mask.outputs["Value"], 0.78, clamp=True, loc=(-540, -120))

    # Soft contact shadow right under pleated skirt hem (z=0.775 -> v ~= 0.878)
    hem_shadow = map_range_node(nodes, links, uv_sep.outputs["Y"], 0.845, 0.910, 1.0, 0.40, loc=(-860, -210))

    # ---- Layer Weight for sheer dark charcoal-black nylon over warm skin ----
    lw = nodes.new("ShaderNodeLayerWeight")
    lw.location = (-1060, 40)
    lw.inputs["Blend"].default_value = 0.46

    # Authentic ~25-30 denier dark sheer charcoal-black nylon: velvety dark silhouette, delicate peachy center
    nylon_density_base = map_range_node(nodes, links, lw.outputs["Facing"], 0.0, 0.44, 0.905, 0.992, loc=(-820, 40))
    # Slightly thinner sheen over rounded patella so rosy knee blush reads softly through tights
    knee_thin = math_node(nodes, links, "MULTIPLY", knee_blush_mask.outputs["Value"], 0.17, clamp=True, loc=(-660, 140))
    nylon_density_knee = math_node(nodes, links, "SUBTRACT", nylon_density_base.outputs["Result"], knee_thin.outputs["Value"], clamp=True, loc=(-660, 40))
    nylon_density_knit = math_node(nodes, links, "MULTIPLY",
                                   nylon_density_knee.outputs["Value"],
                                   knit_subtle.outputs["Result"],
                                   clamp=True, loc=(-520, 40))

    # AgX-calibrated warm fair peachy skin + rosy knee blush + deep cool charcoal-black nylon
    skin_base = (0.32, 0.190, 0.162, 1.0)
    skin_knee_blush = (0.33, 0.118, 0.112, 1.0)
    skin_wet_base = (0.22, 0.125, 0.095, 1.0)
    skin_wet_blush = (0.22, 0.078, 0.066, 1.0)
    nylon_black = (0.0028, 0.0030, 0.0042, 1.0)
    nylon_dark_rim = (0.0012, 0.0010, 0.0015, 1.0)
    stretch_pale_col = (0.110, 0.096, 0.100, 1.0)

    skin_color_mix = mix_rgba_node(nodes, links, knee_blush_soft.outputs["Value"], skin_base, skin_knee_blush)
    skin_color_mix.location = (-520, -240)
    skin_color = get_rgba_out(skin_color_mix)

    skin_wet_mix = mix_rgba_node(nodes, links, knee_blush_soft.outputs["Value"], skin_wet_base, skin_wet_blush)
    skin_wet_mix.location = (-520, -400)
    skin_color_wet = get_rgba_out(skin_wet_mix)

    base_sheer_mix = mix_rgba_node(nodes, links, nylon_density_knit.outputs["Value"], skin_color, nylon_black)
    base_sheer_mix.location = (-360, 40)
    # Apply subtle dark hem occlusion band under pleated skirt
    base_sheer_hem = mix_rgba_node(nodes, links, hem_shadow.outputs["Result"], (0.0020, 0.0021, 0.0028, 1.0), get_rgba_out(base_sheer_mix))
    base_sheer_hem.location = (-200, 40)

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

    # ---- Irregularity noise for tear edges (subtle organic wobble, never puzzle-piece cutouts) ----
    tear_edge_noise = nodes.new("ShaderNodeTexNoise")
    tear_edge_noise.location = (-1060, 340)
    tear_edge_noise.inputs["Scale"].default_value = 32.0
    tear_edge_noise.inputs["Detail"].default_value = 3.5
    tear_edge_noise.inputs["Roughness"].default_value = 0.52
    links.new(tc.outputs["Object"], tear_edge_noise.inputs["Vector"])

    # Gentle organic edge wobble centered around 0 (natural snagged edge, never puzzle-piece cutouts)
    tear_noise_centered = map_range_node(nodes, links, tear_edge_noise.outputs["Fac"], 0.25, 0.75, -0.086, 0.086, loc=(-840, 340))
    # Only perturb where tear_scaled > 0 so untouched nylon stays perfectly clean
    tear_active = map_range_node(nodes, links, tear_scaled.outputs["Value"], 0.02, 0.14, 0.0, 1.0, loc=(-660, 440))
    tear_noise_masked = math_node(nodes, links, "MULTIPLY",
                                  tear_noise_centered.outputs["Result"],
                                  tear_active.outputs["Result"], loc=(-500, 360))
    tear_noisy = math_node(nodes, links, "ADD",
                           tear_scaled.outputs["Value"],
                           tear_noise_masked.outputs["Value"],
                           clamp=True, loc=(-320, 490))

    # ---- Tear stages: Soft feathered tension halo -> Razor-thin dark curled rim -> Open oval skin hole ----
    # Low-opacity stretched fiber halo fading smoothly outward (no thick chalky sticker outline!)
    stretch_in = map_range_node(nodes, links, tear_noisy.outputs["Value"], 0.24, 0.452, 0.0, 1.0, loc=(-120, 620))
    stretch_out = map_range_node(nodes, links, tear_noisy.outputs["Value"], 0.458, 0.486, 1.0, 0.0, loc=(-120, 460))
    stretch_band = math_node(nodes, links, "MULTIPLY", stretch_in.outputs["Result"], stretch_out.outputs["Result"], clamp=True, loc=(80, 560))

    # Razor-thin dark curled nylon rim right outside the hole lip (crisp plateau avoids AA fade!)
    rim_in = map_range_node(nodes, links, tear_noisy.outputs["Value"], 0.462, 0.478, 0.0, 1.0, loc=(-120, 300))
    rim_out = map_range_node(nodes, links, tear_noisy.outputs["Value"], 0.497, 0.511, 1.0, 0.0, loc=(-120, 140))
    rim_mask = math_node(nodes, links, "MULTIPLY", rim_in.outputs["Result"], rim_out.outputs["Result"], clamp=True, loc=(80, 220))

    # Crisp clean almond-oval open hole mask (> 0.502)
    hole_mask = map_range_node(nodes, links, tear_noisy.outputs["Value"], 0.498, 0.518, 0.0, 1.0, loc=(80, 40))

    # ---- Organic wispy tapering vertical ladder runs + subtle horizontal rungs ----
    # Reuse macro_noise for gentle UV warp (zero extra shader cost!) so runs bow organically around leg contours
    lad_warp_du = map_range_node(nodes, links, macro_noise.outputs["Fac"], 0.25, 0.75, -0.011, 0.011, loc=(-1020, 1080))
    lad_u_warped = math_node(nodes, links, "ADD", uv_sep.outputs["X"], lad_warp_du.outputs["Result"], loc=(-880, 1080))
    lad_uv_warped = nodes.new("ShaderNodeCombineXYZ")
    lad_uv_warped.location = (-740, 1080)
    links.new(lad_u_warped.outputs["Value"], lad_uv_warped.inputs["X"])
    links.new(uv_sep.outputs["Y"], lad_uv_warped.inputs["Y"])

    # Delicate vertical run channels (multi-octave noise gives varied primary + wispy micro strands)
    lad_map = nodes.new("ShaderNodeMapping")
    lad_map.location = (-840, 920)
    lad_map.inputs["Scale"].default_value = (72.0, 1.8, 1.0)
    links.new(lad_uv_warped.outputs["Vector"], lad_map.inputs["Vector"])

    lad_noise = nodes.new("ShaderNodeTexNoise")
    lad_noise.location = (-640, 920)
    lad_noise.inputs["Scale"].default_value = 1.8
    lad_noise.inputs["Detail"].default_value = 4.0
    lad_noise.inputs["Roughness"].default_value = 0.60
    links.new(lad_map.outputs["Vector"], lad_noise.inputs["Vector"])
    lad_lines = map_range_node(nodes, links, lad_noise.outputs["Fac"], 0.40, 0.60, 0.0, 1.0, loc=(-440, 920))

    # Reuse lad_noise for wispy vertical knit-fiber breakup inside tension halo (zero extra cost!)
    halo_fibers = map_range_node(nodes, links, lad_noise.outputs["Fac"], 0.24, 0.74, 0.35, 1.0, loc=(0, 680))
    stretch_wispy = math_node(nodes, links, "MULTIPLY", stretch_band.outputs["Value"], halo_fibers.outputs["Result"], clamp=True, loc=(160, 580))
    stretch_mask = math_node(nodes, links, "MULTIPLY", stretch_wispy.outputs["Value"], ctrl_stretch.outputs[0], clamp=True, loc=(260, 560))

    # Organic wispy tapering zone (reuse macro_noise for staggered organic tail lengths)
    lad_tail_break = map_range_node(nodes, links, macro_noise.outputs["Fac"], 0.20, 0.78, 0.42, 1.0, loc=(-440, 620))
    lad_zone_raw = map_range_node(nodes, links, ladder_scaled.outputs["Value"], 0.06, 0.44, 0.0, 1.0, loc=(-440, 500))
    lad_zone = math_node(nodes, links, "MULTIPLY", lad_zone_raw.outputs["Result"], lad_tail_break.outputs["Result"], clamp=True, loc=(-260, 580))

    # Suppress ladders right inside open hole
    not_hole = map_range_node(nodes, links, hole_mask.outputs["Result"], 0.0, 1.0, 1.0, 0.0, loc=(240, 20))
    lad_mask_raw = math_node(nodes, links, "MULTIPLY", lad_lines.outputs["Result"], lad_zone.outputs["Value"], clamp=True, loc=(60, 820))
    lad_mask = math_node(nodes, links, "MULTIPLY", lad_mask_raw.outputs["Value"], not_hole.outputs["Result"], clamp=True, loc=(260, 820))

    # Subtle fine horizontal ladder rungs/threads bridging across the sheer vertical runs
    rung_wave = nodes.new("ShaderNodeTexWave")
    rung_wave.location = (-560, 1180)
    rung_wave.wave_type = "BANDS"
    rung_wave.bands_direction = "Y"
    rung_wave.inputs["Scale"].default_value = 64.0
    rung_wave.inputs["Distortion"].default_value = 1.8
    rung_wave.inputs["Detail"].default_value = 0.0
    links.new(lad_uv_warped.outputs["Vector"], rung_wave.inputs["Vector"])
    rung_thin = map_range_node(nodes, links, rung_wave.outputs["Fac"], 0.46, 0.86, 0.0, 1.0, loc=(-360, 1180))
    lad_rungs = math_node(nodes, links, "MULTIPLY", lad_mask.outputs["Value"], rung_thin.outputs["Result"], clamp=True, loc=(440, 960))
    lad_bg = math_node(nodes, links, "MULTIPLY", lad_mask.outputs["Value"], 0.72, clamp=True, loc=(440, 800))

    # ---- Wetness & procedural downward organic liquid rivulets + pin-beads ----
    # Use rest-pose Object coords (seamless across front -Y; sticks to moving leg)
    wet_sep_obj = nodes.new("ShaderNodeSeparateXYZ")
    wet_sep_obj.location = (-1320, -980)
    links.new(tc.outputs["Object"], wet_sep_obj.inputs["Vector"])

    # Gentle organic domain warp so trails meander like liquid following knit tension
    wet_warp_noise = nodes.new("ShaderNodeTexNoise")
    wet_warp_noise.location = (-1320, -1220)
    wet_warp_noise.inputs["Scale"].default_value = 26.0
    wet_warp_noise.inputs["Detail"].default_value = 2.0
    wet_warp_noise.inputs["Roughness"].default_value = 0.45
    links.new(tc.outputs["Object"], wet_warp_noise.inputs["Vector"])

    wet_warp_dx = map_range_node(nodes, links, wet_warp_noise.outputs["Fac"], 0.25, 0.75, -0.0085, 0.0085, clamp=True, loc=(-1120, -1180))
    wet_warp_dz = map_range_node(nodes, links, wet_warp_noise.outputs["Fac"], 0.25, 0.75, -0.005, 0.005, clamp=True, loc=(-1120, -1340))
    wet_wx = math_node(nodes, links, "ADD", wet_sep_obj.outputs["X"], wet_warp_dx.outputs["Result"], loc=(-940, -1040))
    wet_wz = math_node(nodes, links, "ADD", wet_sep_obj.outputs["Z"], wet_warp_dz.outputs["Result"], loc=(-940, -1200))

    wet_warped_pos = nodes.new("ShaderNodeCombineXYZ")
    wet_warped_pos.location = (-780, -1120)
    links.new(wet_wx.outputs["Value"], wet_warped_pos.inputs["X"])
    wet_wy_s = math_node(nodes, links, "MULTIPLY", wet_sep_obj.outputs["Y"], 0.35, loc=(-940, -1340))
    links.new(wet_wy_s.outputs["Value"], wet_warped_pos.inputs["Y"])
    links.new(wet_wz.outputs["Value"], wet_warped_pos.inputs["Z"])

    # 1. Soft damp fabric soak halo (darkens gently, NO flat clearcoat mirror pill!)
    wet_edge_noise = nodes.new("ShaderNodeTexNoise")
    wet_edge_noise.location = (-1060, -1000)
    wet_edge_noise.inputs["Scale"].default_value = 22.0
    wet_edge_noise.inputs["Detail"].default_value = 5.0
    wet_edge_noise.inputs["Roughness"].default_value = 0.62
    links.new(tc.outputs["Object"], wet_edge_noise.inputs["Vector"])

    wet_noise_centered = map_range_node(nodes, links, wet_edge_noise.outputs["Fac"], 0.25, 0.75, -0.26, 0.26, loc=(-840, -1000))
    wet_active = map_range_node(nodes, links, wet_scaled.outputs["Value"], 0.02, 0.16, 0.0, 1.0, loc=(-660, -900))
    wet_noise_masked = math_node(nodes, links, "MULTIPLY",
                                 wet_noise_centered.outputs["Result"],
                                 wet_active.outputs["Result"], loc=(-480, -960))
    wet_noisy = math_node(nodes, links, "ADD",
                          wet_scaled.outputs["Value"],
                          wet_noise_masked.outputs["Value"],
                          clamp=True, loc=(-300, -860))
    damp_raw = map_range_node(nodes, links, wet_noisy.outputs["Value"], 0.18, 0.72, 0.0, 1.0, loc=(-120, -860))
    damp_mask = math_node(nodes, links, "MULTIPLY", damp_raw.outputs["Result"], 0.94, clamp=True, loc=(60, -860))

    # 2. Thin meandering vertical liquid rivulets via contour ridges of warped noise
    riv_map = nodes.new("ShaderNodeMapping")
    riv_map.location = (-600, -1240)
    riv_map.inputs["Scale"].default_value = (98.0, 42.0, 8.2)
    links.new(wet_warped_pos.outputs["Vector"], riv_map.inputs["Vector"])

    riv_noise = nodes.new("ShaderNodeTexNoise")
    riv_noise.location = (-420, -1240)
    riv_noise.inputs["Scale"].default_value = 1.0
    riv_noise.inputs["Detail"].default_value = 2.0
    riv_noise.inputs["Roughness"].default_value = 0.45
    links.new(riv_map.outputs["Vector"], riv_noise.inputs["Vector"])

    riv_dist = math_node(nodes, links, "SUBTRACT", riv_noise.outputs["Fac"], 0.5, loc=(-240, -1240))
    riv_abs = math_node(nodes, links, "ABSOLUTE", riv_dist.outputs["Value"], loc=(-80, -1240))
    riv_ridge = map_range_node(nodes, links, riv_abs.outputs["Value"], 0.056, 0.009, 0.0, 1.0, loc=(80, -1240))

    # Secondary hair-thin trickles branching around the primary rivulets
    riv_map2 = nodes.new("ShaderNodeMapping")
    riv_map2.location = (-600, -1440)
    riv_map2.inputs["Scale"].default_value = (165.0, 62.0, 11.0)
    links.new(wet_warped_pos.outputs["Vector"], riv_map2.inputs["Vector"])

    riv_noise2 = nodes.new("ShaderNodeTexNoise")
    riv_noise2.location = (-420, -1440)
    riv_noise2.inputs["Scale"].default_value = 1.0
    riv_noise2.inputs["Detail"].default_value = 2.0
    riv_noise2.inputs["Roughness"].default_value = 0.45
    links.new(riv_map2.outputs["Vector"], riv_noise2.inputs["Vector"])

    riv_dist2 = math_node(nodes, links, "SUBTRACT", riv_noise2.outputs["Fac"], 0.5, loc=(-240, -1440))
    riv_abs2 = math_node(nodes, links, "ABSOLUTE", riv_dist2.outputs["Value"], loc=(-80, -1440))
    riv_ridge2 = map_range_node(nodes, links, riv_abs2.outputs["Value"], 0.052, 0.009, 0.0, 0.80, loc=(80, -1440))

    riv_combined = math_node(nodes, links, "MAXIMUM", riv_ridge.outputs["Result"], riv_ridge2.outputs["Result"], clamp=True, loc=(240, -1300))

    # Organic vertical breakup so trails taper into broken glistening runs of varying lengths
    break_map = nodes.new("ShaderNodeMapping")
    break_map.location = (-600, -1620)
    break_map.inputs["Scale"].default_value = (82.0, 35.0, 18.0)
    links.new(wet_warped_pos.outputs["Vector"], break_map.inputs["Vector"])

    break_noise = nodes.new("ShaderNodeTexNoise")
    break_noise.location = (-420, -1620)
    break_noise.inputs["Scale"].default_value = 1.0
    break_noise.inputs["Detail"].default_value = 3.0
    break_noise.inputs["Roughness"].default_value = 0.55
    links.new(break_map.outputs["Vector"], break_noise.inputs["Vector"])

    # Softly raise cutoff threshold as wet_scaled weakens so only 1-2 slender tips survive near bottom
    drip_zone = map_range_node(nodes, links, wet_scaled.outputs["Value"], 0.04, 0.48, 0.0, 1.0, loc=(-240, -1080))
    break_mod = math_node(nodes, links, "MULTIPLY", break_noise.outputs["Fac"], drip_zone.outputs["Result"], loc=(-80, -1580))
    break_mask = map_range_node(nodes, links, break_mod.outputs["Value"], 0.18, 0.46, 0.0, 1.0, loc=(100, -1580))

    rivulet_mask = math_node(nodes, links, "MULTIPLY", riv_combined.outputs["Value"], break_mask.outputs["Result"], clamp=True, loc=(400, -1300))

    # 3. Tiny teardrop clinging beads/droplets along the wet trails
    bead_map = nodes.new("ShaderNodeMapping")
    bead_map.location = (-600, -1820)
    bead_map.inputs["Scale"].default_value = (1.0, 1.0, 0.54)  # slightly vertically elongated droplets
    links.new(wet_warped_pos.outputs["Vector"], bead_map.inputs["Vector"])

    bead_vor = nodes.new("ShaderNodeTexVoronoi")
    bead_vor.location = (-420, -1820)
    bead_vor.feature = "F1"
    bead_vor.distance = "EUCLIDEAN"
    bead_vor.inputs["Scale"].default_value = 130.0
    links.new(bead_map.outputs["Vector"], bead_vor.inputs["Vector"])

    bead_dots = map_range_node(nodes, links, bead_vor.outputs["Distance"], 0.26, 0.05, 0.0, 1.0, loc=(-200, -1820))
    bead_zone_w = map_range_node(nodes, links, wet_scaled.outputs["Value"], 0.10, 0.46, 0.0, 1.0, loc=(-200, -1980))
    # Gate beads loosely near trails & damp core so they cluster realistically
    riv_halo = math_node(nodes, links, "MAXIMUM", rivulet_mask.outputs["Value"], map_range_node(nodes, links, riv_abs.outputs["Value"], 0.16, 0.02, 0.0, 0.70, loc=(80, -1740)).outputs["Result"], clamp=True, loc=(240, -1740))
    bead_cluster = math_node(nodes, links, "MULTIPLY", bead_dots.outputs["Result"], riv_halo.outputs["Value"], clamp=True, loc=(400, -1780))
    bead_mask = math_node(nodes, links, "MULTIPLY", bead_cluster.outputs["Value"], bead_zone_w.outputs["Result"], clamp=True, loc=(560, -1780))

    # Suppress heavy liquid ridge bump / harsh glare on bare skin inside open hole; keep silky on nylon
    hole_wet_scale = map_range_node(nodes, links, hole_mask.outputs["Result"], 0.0, 1.0, 1.0, 0.14, loc=(560, -1420))
    rivulet_nylon = math_node(nodes, links, "MULTIPLY", rivulet_mask.outputs["Value"], hole_wet_scale.outputs["Result"], clamp=True, loc=(560, -1280))
    bead_nylon = math_node(nodes, links, "MULTIPLY", bead_mask.outputs["Value"], hole_wet_scale.outputs["Result"], clamp=True, loc=(660, -1700))

    # Glossy liquid mask (ONLY thin rivulets + pinpoint beads catch sharp coat/specular!)
    liquid_mask = math_node(nodes, links, "MAXIMUM", rivulet_nylon.outputs["Value"], bead_nylon.outputs["Value"], clamp=True, loc=(740, -1420))
    # Combined moisture mask for subtle dampening & wet edge transitions
    wet_final = math_node(nodes, links, "MAXIMUM", damp_mask.outputs["Value"], liquid_mask.outputs["Value"], clamp=True, loc=(740, -980))

    # ---- Compose Base Color ----
    # 1. Start with sheer black-over-skin
    # 2. Apply wetness darkening & clinging contrast (darker sheer nylon showing richer skin tone slightly)
    wet_cling_density = map_range_node(nodes, links, lw.outputs["Facing"], 0.0, 0.62, 0.935, 0.998, loc=(-360, -600))
    wet_nylon_col = mix_rgba_node(nodes, links, wet_cling_density.outputs["Result"], skin_color_wet, (0.0011, 0.0012, 0.0019, 1.0))
    wet_nylon_col.location = (-100, -560)

    # ---- Wetness darkening & clinging contrast (only damp halo/trails darken slightly, rich charcoal-brown) ----
    damp_col_fac = math_node(nodes, links, "MULTIPLY", damp_mask.outputs["Value"], 0.95, clamp=True, loc=(120, -760))
    col_wet = mix_rgba_node(nodes, links, damp_col_fac.outputs["Value"],
                            get_rgba_out(base_sheer_hem),
                            get_rgba_out(wet_nylon_col))
    col_wet.location = (220, -180)

    # 3. Apply ladder runs (sheer warm skin-tinted vertical runs + delicate fine horizontal rungs)
    ladder_bg_col = (0.185, 0.118, 0.096, 1.0)
    ladder_rung_col = (0.255, 0.182, 0.158, 1.0)
    col_ladder_bg = mix_rgba_node(nodes, links, lad_bg.outputs["Value"],
                                  get_rgba_out(col_wet),
                                  ladder_bg_col)
    col_ladder_bg.location = (380, 260)
    lad_rung_fac = math_node(nodes, links, "MULTIPLY", lad_rungs.outputs["Value"], 0.82, clamp=True, loc=(440, 1080))
    col_ladder = mix_rgba_node(nodes, links, lad_rung_fac.outputs["Value"],
                               get_rgba_out(col_ladder_bg),
                               ladder_rung_col)
    col_ladder.location = (540, 260)

    # 4. Apply low-opacity feathered tension halo (never a thick chalky sticker border)
    stretch_fac = math_node(nodes, links, "MULTIPLY", stretch_mask.outputs["Value"], 0.34, clamp=True, loc=(440, 520))
    col_stretch = mix_rgba_node(nodes, links, stretch_fac.outputs["Value"],
                                get_rgba_out(col_ladder),
                                stretch_pale_col)
    col_stretch.location = (700, 320)

    # 5. Apply razor-thin dark curled torn rim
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
    # Silky tensioned nylon sheen (0.28-0.37) contrasting against softer matte-satin bare skin (0.52)
    stretch_map = nodes.new("ShaderNodeMapping")
    stretch_map.location = (-160, -440)
    stretch_map.inputs["Scale"].default_value = (42.0, 2.8, 1.0)
    links.new(tc.outputs["UV"], stretch_map.inputs["Vector"])
    stretch_noise = nodes.new("ShaderNodeTexNoise")
    stretch_noise.location = (20, -440)
    stretch_noise.inputs["Scale"].default_value = 1.6
    stretch_noise.inputs["Detail"].default_value = 2.0
    links.new(stretch_map.outputs["Vector"], stretch_noise.inputs["Vector"])

    macro_rough = map_range_node(nodes, links, macro_noise.outputs["Fac"], 0.0, 1.0, 0.45, 0.52, loc=(220, -440))
    stretch_r_var = map_range_node(nodes, links, stretch_noise.outputs["Fac"], 0.25, 0.75, -0.025, 0.025, loc=(220, -600))
    base_rough_sum = math_node(nodes, links, "ADD", macro_rough.outputs["Result"], stretch_r_var.outputs["Result"], clamp=True, loc=(360, -440))

    rough_stretch = mix_float_node(nodes, links, stretch_mask.outputs["Value"],
                                   base_rough_sum.outputs["Value"], 0.56)
    rough_stretch.location = (500, -440)
    rough_hole = mix_float_node(nodes, links, hole_mask.outputs["Result"],
                                get_float_out(rough_stretch), 0.52)
    rough_hole.location = (720, -440)
    # Wetness: soft damp satin nylon (~0.20), bare skin inside hole stays silky via hole_wet_scale, liquid stays glossy (~0.045)
    damp_nylon_r = math_node(nodes, links, "MULTIPLY", damp_mask.outputs["Value"], hole_wet_scale.outputs["Result"], clamp=True, loc=(790, -520))
    rough_damp = mix_float_node(nodes, links, damp_nylon_r.outputs["Value"],
                                get_float_out(rough_hole), 0.20)
    rough_damp.location = (860, -440)
    rough_final = mix_float_node(nodes, links, liquid_mask.outputs["Value"],
                                 get_float_out(rough_damp), 0.045)
    rough_final.location = (1040, -440)
    links.new(get_float_out(rough_final), bsdf.inputs["Roughness"])

    # ---- Clearcoat strictly fractured along thin liquid rivulets & pin-beads (NO flat white pill!) ----
    coat_liq = math_node(nodes, links, "MULTIPLY", liquid_mask.outputs["Value"], 1.00, clamp=True, loc=(860, -640))
    coat_damp = math_node(nodes, links, "MULTIPLY", damp_mask.outputs["Value"], 0.03, clamp=True, loc=(860, -780))
    coat_sum = math_node(nodes, links, "MAXIMUM", coat_liq.outputs["Value"], coat_damp.outputs["Value"], clamp=True, loc=(1040, -640))
    links.new(coat_sum.outputs["Value"], bsdf.inputs["Coat Weight"])

    # ---- Sheen (stronger on intact/stretched dry nylon, suppressed on wet/hole) ----
    dry_mask = map_range_node(nodes, links, wet_final.outputs["Value"], 0.0, 1.0, 1.0, 0.22, loc=(720, -240))
    sheen_base = math_node(nodes, links, "MULTIPLY", dry_mask.outputs["Result"], not_hole.outputs["Result"], clamp=True, loc=(940, -240))
    sheen_amt = math_node(nodes, links, "MULTIPLY", sheen_base.outputs["Value"], 0.10, clamp=True, loc=(1140, -240))
    links.new(sheen_amt.outputs["Value"], bsdf.inputs["Sheen Weight"])

    # ---- Subtle Bump: knit weave + raised torn rim + curved meniscus on wet rivulets/beads ----
    bump_knit = math_node(nodes, links, "MULTIPLY", knit_subtle.outputs["Result"], not_hole.outputs["Result"], loc=(640, -880))
    bump_knit_s = math_node(nodes, links, "MULTIPLY", bump_knit.outputs["Value"], 0.12, loc=(820, -880))
    bump_rim_s = math_node(nodes, links, "MULTIPLY", rim_mask.outputs["Value"], 1.45, loc=(820, -1040))
    bump_riv_s = math_node(nodes, links, "MULTIPLY", rivulet_nylon.outputs["Value"], 0.72, loc=(820, -1200))
    bump_bead_s = math_node(nodes, links, "MULTIPLY", bead_nylon.outputs["Value"], 1.32, loc=(820, -1340))
    bump_wet_s = math_node(nodes, links, "ADD", bump_riv_s.outputs["Value"], bump_bead_s.outputs["Value"], loc=(980, -1260))
    bump_sum_base = math_node(nodes, links, "ADD", bump_knit_s.outputs["Value"], bump_rim_s.outputs["Value"], loc=(980, -940))
    bump_sum = math_node(nodes, links, "ADD", bump_sum_base.outputs["Value"], bump_wet_s.outputs["Value"], loc=(1100, -1040))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (1260, -840)
    bump.inputs["Strength"].default_value = 0.24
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

    # Keyframes: (frame, x_offset_from_leg_center, z_height, y_push, scale_xyz)
    # y_push < 0 pulls brush forward away from front (-Y) surface so no tear paints during lift/skip.
    # Knee patella sticks out ~9mm in -Y; shin crest sticks out ~4mm in -Y.
    keyframes = [
        (1,   -0.140, 0.560, -0.150, (1.02, 1.00, 1.05)),  # undamaged frame 1
        (14,  -0.025, 0.520, -0.125, (1.02, 1.00, 1.05)),  # approaching right knee
        (22,  -0.006, 0.506, -0.006, (1.02, 1.00, 1.05)),  # touch front patella center
        (40,  -0.005, 0.502, -0.005, (1.02, 1.00, 1.05)),  # press clean vertical-oval knee tear
        (56,  -0.004, 0.498, -0.005, (1.02, 1.00, 1.05)),  # finish knee tear smoothly
        (64,  -0.004, 0.486, -0.135, (1.00, 1.00, 1.00)),  # lift cleanly off knee (no continuous trench!)
        (72,  -0.002, 0.420, -0.145, (0.85, 0.95, 0.92)),  # hovered clear above bridge by frame 72
        (82,   0.001, 0.352, -0.135, (0.76, 0.90, 0.84)),  # approach lower/upper shin cleanly
        (90,   0.001, 0.344, -0.003, (0.76, 0.90, 0.84)),  # touch shin crest for second distinct tear
        (108,  0.002, 0.338, -0.003, (0.76, 0.90, 0.84)),  # press sleek smaller almond shin tear
        (122,  0.002, 0.334, -0.003, (0.76, 0.90, 0.84)),  # finish shin tear smoothly
        (130, -0.025, 0.315, -0.130, (0.76, 0.90, 0.84)),  # lift cleanly off shin
        (144, -0.140, 0.280, -0.155, (0.76, 0.90, 0.84)),  # end clear of leg (damage persists!)
    ]

    for frame, dx, z, y_push, scl in keyframes:
        surf = front_surface_point(leg_x_offset, z)
        # Note: y_push > 0 pushes slightly inside (-Y is front, so +Y moves closer/into leg)
        brush.location = Vector((surf.x + dx, surf.y + y_push, surf.z))
        brush.scale = Vector(scl)
        brush.keyframe_insert(data_path="location", frame=frame)
        brush.keyframe_insert(data_path="scale", frame=frame)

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

    # Gentle low-frequency organic wobble exclusively for tear edges (no puzzle-piece distortion)
    t_noise = nodes.new("ShaderNodeTexNoise")
    t_noise.location = (-680, -820)
    t_noise.inputs["Scale"].default_value = 16.0
    t_noise.inputs["Detail"].default_value = 2.5
    t_noise.inputs["Roughness"].default_value = 0.50
    links.new(pos.outputs["Position"], t_noise.inputs["Vector"])

    tn_center = _gn_vec_math(nodes, links, "SUBTRACT", t_noise.outputs["Color"], (0.5, 0.5, 0.5), loc=(-500, -820))
    tn_amp = _gn_vec_math(nodes, links, "SCALE", tn_center.outputs["Vector"], loc=(-340, -820))
    tn_amp.inputs["Scale"].default_value = 0.0068
    delta_tear_raw = _gn_vec_math(nodes, links, "ADD", delta_raw.outputs["Vector"], tn_amp.outputs["Vector"], loc=(-460, 260))

    # Scale tear & ladder brush coordinates by ObjectInfo Scale so shin tear is sleeker & smaller than knee tear
    delta_tear_scaled = _gn_vec_math(nodes, links, "DIVIDE", delta_tear_raw.outputs["Vector"], obj_info.outputs["Scale"], loc=(-340, 260))
    delta_lad_scaled = _gn_vec_math(nodes, links, "DIVIDE", delta_raw.outputs["Vector"], obj_info.outputs["Scale"], loc=(-340, 40))

    # --- Compute brush contributions ---
    # 1. Tear footprint: graceful vertical-oval / almond lens (slightly narrower at top & bottom poles)
    tear_norm = _gn_vec_math(nodes, links, "MULTIPLY", delta_tear_scaled.outputs["Vector"], (1.0 / 0.041, 1.0 / 0.040, 1.0 / 0.064), loc=(-260, 260))
    t_sep = nodes.new("ShaderNodeSeparateXYZ")
    t_sep.location = (-120, 260)
    links.new(tear_norm.outputs["Vector"], t_sep.inputs["Vector"])
    tz2_raw = _gn_math(nodes, links, "MULTIPLY", t_sep.outputs["Z"], t_sep.outputs["Z"], loc=(0, 340))
    tz2 = _gn_map_range(nodes, links, tz2_raw.outputs["Value"], 0.0, 1.5, 0.0, 1.5, clamp=True, loc=(10, 340))
    almond_pinch = _gn_math(nodes, links, "MULTIPLY", tz2.outputs["Result"], 0.45, loc=(40, 340))
    almond_w = _gn_math(nodes, links, "ADD", almond_pinch.outputs["Value"], 1.0, loc=(60, 340))
    tx_almond = _gn_math(nodes, links, "MULTIPLY", t_sep.outputs["X"], almond_w.outputs["Value"], loc=(80, 280))
    t_comb = nodes.new("ShaderNodeCombineXYZ")
    t_comb.location = (100, 260)
    links.new(tx_almond.outputs["Value"], t_comb.inputs["X"])
    links.new(t_sep.outputs["Y"], t_comb.inputs["Y"])
    links.new(t_sep.outputs["Z"], t_comb.inputs["Z"])
    t_dist = _gn_vec_math(nodes, links, "LENGTH", t_comb.outputs["Vector"], loc=(120, 260))
    brush_tear = _gn_map_range(nodes, links, t_dist.outputs["Value"], 0.14, 1.00, 1.0, 0.0, clamp=True, loc=(140, 260)).outputs["Result"]

    # 2. Ladder footprint: slender horizontally, smoothly tapering far above & below each oval tear
    brush_ladder = _gn_elliptical_falloff(
        nodes, links, delta_lad_scaled.outputs["Vector"],
        (1.0 / 0.036, 1.0 / 0.044, 1.0 / 0.220),
        inner_r=0.14, outer_r=1.00, loc_y=40, label="LadderShape"
    )

    # 3. Wet footprint (smoothly graded moisture trail shifted downward in Z for gravity drip origin)
    wet_offset = _gn_vec_math(nodes, links, "ADD", delta_noisy.outputs["Vector"], (0.0, -0.008, 0.060), loc=(-460, -180))
    brush_wet = _gn_elliptical_falloff(
        nodes, links, wet_offset.outputs["Vector"],
        (1.0 / 0.056, 1.0 / 0.068, 1.0 / 0.165),
        inner_r=0.24, outer_r=1.04, loc_y=-180, label="WetShape"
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
        z = 0.86 + t * 0.18
        rx = 0.128 * (1.0 - 0.14 * (1.0 - t) ** 2)
        ry = 0.084 * (1.0 - 0.16 * (1.0 - t) ** 2)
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
    bot_c = bm.verts.new((0.0, 0.004, 0.855))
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
    """Create clean 8-bone armature (Pelvis, Skirt, Thigh/Shin/Foot R & L) with smooth Hermite weights."""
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

    # Secondary skirt bone anchored at waistband center so pleated hem trails hip motion
    skirt_bone = eb.new("Skirt")
    skirt_bone.head = (0.0, 0.0, 1.05)
    skirt_bone.tail = (0.0, 0.0, 0.80)
    skirt_bone.parent = pelvis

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

    # Blend skirt waistband -> Pelvis and pleated hem -> Skirt bone for soft secondary follow-through
    g_sp = skirt.vertex_groups.new(name="Pelvis")
    g_sk = skirt.vertex_groups.new(name="Skirt")
    for v in skirt.data.vertices:
        w_pelvis = _smoothstep(0.95, 1.05, v.co.z)
        w_skirt = 1.0 - w_pelvis
        if w_pelvis > 1e-4:
            g_sp.add([v.index], w_pelvis, "REPLACE")
        if w_skirt > 1e-4:
            g_sk.add([v.index], w_skirt, "REPLACE")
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


def animate_rig(arm_obj):
    """Keyframe lively contrapposto hip sway, knee bends, ankle poise, and delayed skirt follow-through."""
    pb = arm_obj.pose.bones
    for bone in pb:
        bone.rotation_mode = "XYZ"

    deg = math.radians

    def _kf_bone(name, frame, rot_deg=None, loc=None):
        b = pb[name]
        if loc is not None:
            b.location = Vector(loc)
            b.keyframe_insert(data_path="location", frame=frame)
        if rot_deg is not None:
            b.rotation_euler = (deg(rot_deg[0]), deg(rot_deg[1]), deg(rot_deg[2]))
            b.keyframe_insert(data_path="rotation_euler", frame=frame)

    # Note bone local axes verified in Blender 5.3.1:
    # - Pelvis: local X = +X (tilt fwd + / back -), Y = +Z (yaw + -> front toward +X), Z = -Y (sway/roll)
    #   Pelvis location: (world_x, world_z_bob, -world_y)
    # - Thigh/Shin/Foot/Skirt: local X = +X (Thigh - = fwd, Shin + = bend back),
    #   local Y = -Z (yaw), local Z = +Y (+ swings toward -X viewer's left; - swings toward +X viewer's right)
    pose_keys = [
        # Frame 1: Relaxed contrapposto weight shift — close thighs, right knee softly bent & turned out
        {
            "frame": 1,
            "Pelvis":    {"loc": (0.020, -0.008,  0.004), "rot": (-2.0,  4.0, -3.5)},
            "Thigh.R":   {"rot": ( -8.5,  8.5, -0.5)},
            "Shin.R":    {"rot": ( 12.5,  0.0,  1.0)},
            "Foot.R":    {"rot": ( -4.0,  0.0,  0.0)},
            "Thigh.L":   {"rot": ( -2.0, -5.5,  1.5)},
            "Shin.L":    {"rot": (  4.0,  0.0, -1.0)},
            "Foot.L":    {"rot": ( -2.0,  0.0,  0.0)},
        },
        # Frame 36: Soft passing sway dipping knees smoothly
        {
            "frame": 36,
            "Pelvis":    {"loc": (-0.012, -0.020, -0.006), "rot": (-2.0, -3.0,  2.5)},
            "Thigh.R":   {"rot": (-12.5,  3.0, -2.5)},
            "Shin.R":    {"rot": ( 18.5,  0.0,  2.0)},
            "Foot.R":    {"rot": ( -6.0,  0.0,  0.0)},
            "Thigh.L":   {"rot": ( -8.0, -8.0,  3.5)},
            "Shin.L":    {"rot": ( 12.5,  0.0, -2.0)},
            "Foot.L":    {"rot": ( -4.5,  0.0,  0.0)},
        },
        # Frame 72: Playful inward sway — both knees softly bent & tilted together, torn knee faces camera
        {
            "frame": 72,
            "Pelvis":    {"loc": (-0.030, -0.018, -0.005), "rot": (-1.5, -6.5,  5.5)},
            "Thigh.R":   {"rot": (-14.0, -5.0, -5.5)},
            "Shin.R":    {"rot": ( 21.5,  0.0,  4.5)},
            "Foot.R":    {"rot": ( -7.5,  0.0,  0.0)},
            "Thigh.L":   {"rot": ( -7.0, -9.5, -5.5)},
            "Shin.L":    {"rot": ( 12.0,  0.0,  3.0)},
            "Foot.L":    {"rot": ( -5.0,  0.0,  0.0)},
        },
        # Frame 108: Rising graceful sweep opening out
        {
            "frame": 108,
            "Pelvis":    {"loc": (0.018, -0.010,  0.005), "rot": (-2.5,  6.5, -3.0)},
            "Thigh.R":   {"rot": ( -6.5,  9.5,  2.5)},
            "Shin.R":    {"rot": ( 10.0,  0.0, -1.5)},
            "Foot.R":    {"rot": ( -3.5,  0.0,  0.0)},
            "Thigh.L":   {"rot": (-12.0, -5.0,  3.5)},
            "Shin.L":    {"rot": ( 18.5,  0.0, -2.5)},
            "Foot.L":    {"rot": ( -6.5,  0.0,  0.0)},
        },
        # Frame 144: Distinct graceful crossed-step contrapposto (torn knee/shin heroically visible)
        {
            "frame": 144,
            "Pelvis":    {"loc": (0.032, -0.018,  0.005), "rot": (-2.0, -7.0, -5.5)},
            "Thigh.R":   {"rot": (-15.0,  6.5, -6.5)},
            "Shin.R":    {"rot": ( 23.5,  0.0,  5.0)},
            "Foot.R":    {"rot": ( -9.5,  0.0,  0.0)},
            "Thigh.L":   {"rot": (  1.0, -9.5, -2.5)},
            "Shin.L":    {"rot": (  7.5,  0.0, -1.5)},
            "Foot.L":    {"rot": ( -8.0,  0.0,  0.0)},
        },
    ]

    for pk in pose_keys:
        f = pk["frame"]
        for bone_name, vals in pk.items():
            if bone_name == "frame":
                continue
            _kf_bone(bone_name, f, rot_deg=vals.get("rot"), loc=vals.get("loc"))

    # Secondary damped skirt sway lagging slightly behind hip sway/twist, pitched slightly forward (-X)
    # so pleat troughs clear forward-bent thighs cleanly with zero clipping.
    skirt_keys = [
        (1,   (-4.5, -0.8, -1.8)),
        (18,  (-5.0,  0.6, -2.8)),
        (42,  (-5.5, -0.8,  2.4)),
        (78,  (-5.5, -1.8,  3.8)),
        (114, (-5.0,  1.6, -2.4)),
        (144, (-6.2, -1.8, -3.5)),
    ]
    for f, rot_deg in skirt_keys:
        _kf_bone("Skirt", f, rot_deg=rot_deg)

    if arm_obj.animation_data and arm_obj.animation_data.action:
        arm_obj.animation_data.action.name = f"{PREFIX}Rig_Action"
        try:
            for fc in arm_obj.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
        except AttributeError:
            pass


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

    create_lights_and_camera()

    # Stage 2 & 4: procedural sheer black nylon material
    nylon_mat = create_nylon_material()
    leg_r.data.materials.append(nylon_mat)
    leg_l.data.materials.append(nylon_mat)

    # Stage 3: persistent damage brush + Geometry Nodes Simulation Zone on hero right leg.
    # Placed BEFORE Armature modifier so damage paints cleanly in rest space regardless of pose!
    brush = create_animated_brush(leg_x_offset=-hip_x)
    create_damage_geonodes(leg_r, brush)

    # Bind armature AFTER DamageSim so posed knees/shins carry persistent damage attributes accurately
    arm_obj = create_armature_and_bind(leg_r, leg_l, skirt, pelvis_cap=pelvis_cap, hip_x=hip_x)
    animate_rig(arm_obj)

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
