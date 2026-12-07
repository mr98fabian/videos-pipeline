"""
Tadeo 3D — Full volumetric character (Ruta 2, Session 1).
Loads the alley scene from tadeo-planb, then builds a rounded 3D Tadeo:
  - Sphere head with muzzle, raccoon mask (dark band + white surround),
    triangular ears, visible pupils
  - Barrel torso, capsule arms with oversized 4-finger gloves
  - Short legs with big feet, thick ringed tail
  - Toon materials: ShaderToRGB + ColorRamp (sharp shadow) + emission mix
  - Full armature: anatomical shoulders, hip/knee/ankle, 6-bone tail
"""
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix

# ── Paths ──────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
PLANB_BLEND = os.path.join(os.path.dirname(BASE_DIR), "tadeo-planb", "alley_scene.blend")
OUT_BLEND = os.path.join(BASE_DIR, "tadeo_3d.blend")
EVIDENCE_DIR = os.path.join(BASE_DIR, "evidencia")
os.makedirs(EVIDENCE_DIR, exist_ok=True)

# ── Load alley scene ───────────────────────────────────────────
if os.path.exists(PLANB_BLEND):
    bpy.ops.wm.open_mainfile(filepath=PLANB_BLEND)
    print(f"[3D] Loaded alley scene from {PLANB_BLEND}")
else:
    print(f"[3D] WARNING: {PLANB_BLEND} not found, starting fresh")
    bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 100
scene.render.fps = 30

# Remove old 2.5D Tadeo pieces if present
removed = 0
for obj in list(bpy.data.objects):
    if obj.name.startswith("Tadeo_"):
        bpy.data.objects.remove(obj, do_unlink=True)
        removed += 1
if removed:
    print(f"[3D] Removed {removed} old 2.5D pieces")

# ── Color management ───────────────────────────────────────────
scene.view_settings.look = 'AgX - Medium High Contrast'

# ══════════════════════════════════════════════════════════════════
# TOON MATERIALS — ShaderToRGB + ColorRamp for sharp cel shadow,
# mixed with Emission floor so character color stays readable in dark scene.
# Shadow projection preserved via Principled BSDF component.
# ══════════════════════════════════════════════════════════════════

def toon_mat(name, r, g, b, shadow_dark=0.3, emission_str=0.5, emission_mix=0.4):
    """
    Cel-shaded material:
      Principled BSDF → ShaderToRGB → ColorRamp (2-stop sharp)
      mixed with Emission to guarantee minimum brightness.
    Keeps shadow projection on floor.
    emission_str: Emission node Strength (higher = brighter floor)
    emission_mix: fraction of output that is pure emission (0-1)
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    # Clear defaults
    for n in list(nodes):
        nodes.remove(n)

    output = nodes.new('ShaderNodeOutputMaterial')
    output.location = (800, 0)

    # Principled BSDF for shadow interaction
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (-200, 200)
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1)
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    bsdf.inputs["Metallic"].default_value = 0.0

    # ShaderToRGB
    s2rgb = nodes.new('ShaderNodeShaderToRGB')
    s2rgb.location = (100, 200)
    links.new(bsdf.outputs["BSDF"], s2rgb.inputs["Shader"])

    # ColorRamp — sharp 2-stop cel shadow
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.location = (300, 200)
    ramp.color_ramp.interpolation = 'CONSTANT'
    # Shadow color (dark version of base)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (r * shadow_dark, g * shadow_dark, b * shadow_dark, 1)
    ramp.color_ramp.elements[1].position = 0.30
    ramp.color_ramp.elements[1].color = (r, g, b, 1)
    links.new(s2rgb.outputs["Color"], ramp.inputs["Fac"])

    # Emission floor — guarantees minimum visibility in dark alley
    emission = nodes.new('ShaderNodeEmission')
    emission.location = (100, -100)
    emission.inputs["Color"].default_value = (r, g, b, 1)
    emission.inputs["Strength"].default_value = emission_str

    # Mix: (1-emission_mix)% toon ramp + emission_mix% emission
    mix = nodes.new('ShaderNodeMixShader')
    mix.location = (550, 100)
    mix.inputs["Fac"].default_value = emission_mix

    # Diffuse BSDF from ramp color (to cast shadows)
    diffuse = nodes.new('ShaderNodeBsdfDiffuse')
    diffuse.location = (500, 250)
    links.new(ramp.outputs["Color"], diffuse.inputs["Color"])

    links.new(diffuse.outputs["BSDF"], mix.inputs[1])
    links.new(emission.outputs["Emission"], mix.inputs[2])
    links.new(mix.outputs["Shader"], output.inputs["Surface"])

    return mat


# Locked color values — emission tuned per brightness to survive dark alley
# White/light parts: high emission (str=3.0, mix=0.55) so they punch >200 sRGB
# Dark parts: low emission (str=0.3, mix=0.2) — shadow reads naturally
MAT_WHITE     = toon_mat("Tadeo3D_White",     1.0,  1.0,  1.0,  shadow_dark=0.65, emission_str=4.0, emission_mix=0.55)
MAT_BLACK     = toon_mat("Tadeo3D_Black",     0.04, 0.04, 0.04, shadow_dark=0.5,  emission_str=0.3, emission_mix=0.15)
MAT_GREY      = toon_mat("Tadeo3D_Grey",      0.33, 0.33, 0.33, shadow_dark=0.5,  emission_str=1.5, emission_mix=0.35)
MAT_MASK_DARK = toon_mat("Tadeo3D_MaskDark",  0.08, 0.08, 0.08, shadow_dark=0.5,  emission_str=0.5, emission_mix=0.20)
MAT_BELLY     = toon_mat("Tadeo3D_Belly",     0.75, 0.75, 0.75, shadow_dark=0.5,  emission_str=3.0, emission_mix=0.50)
MAT_EAR_INNER = toon_mat("Tadeo3D_EarInner",  0.60, 0.60, 0.60, shadow_dark=0.5,  emission_str=2.0, emission_mix=0.40)
MAT_NOSE      = toon_mat("Tadeo3D_Nose",      0.15, 0.15, 0.15, shadow_dark=0.5,  emission_str=0.5, emission_mix=0.20)
MAT_PUPIL     = toon_mat("Tadeo3D_Pupil",     0.02, 0.02, 0.02, shadow_dark=0.8,  emission_str=0.2, emission_mix=0.10)
MAT_EYE_WHITE = toon_mat("Tadeo3D_EyeWhite",  0.95, 0.95, 0.95, shadow_dark=0.7,  emission_str=4.0, emission_mix=0.55)
MAT_TAIL_DARK = toon_mat("Tadeo3D_TailDark",  0.06, 0.06, 0.06, shadow_dark=0.5,  emission_str=0.3, emission_mix=0.15)
MAT_TAIL_LIGHT= toon_mat("Tadeo3D_TailLight", 0.50, 0.50, 0.50, shadow_dark=0.5,  emission_str=2.0, emission_mix=0.40)
MAT_GLOVE     = toon_mat("Tadeo3D_Glove",     1.0,  1.0,  1.0,  shadow_dark=0.6,  emission_str=5.0, emission_mix=0.55)

# ══════════════════════════════════════════════════════════════════
# COLLECTION for Tadeo
# ══════════════════════════════════════════════════════════════════
if "Tadeo3D" not in bpy.data.collections:
    tadeo_col = bpy.data.collections.new("Tadeo3D")
    scene.collection.children.link(tadeo_col)
else:
    tadeo_col = bpy.data.collections["Tadeo3D"]

def link_to_tadeo(obj):
    """Link object to Tadeo3D collection, unlink from Scene collection."""
    tadeo_col.objects.link(obj)
    if obj.name in scene.collection.objects:
        scene.collection.objects.unlink(obj)


# ══════════════════════════════════════════════════════════════════
# HELPER: smooth mesh creation
# ══════════════════════════════════════════════════════════════════
def make_sphere(name, radius, location, material, segments=24, rings=16):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    link_to_tadeo(obj)

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings,
                               radius=radius)
    bm.to_mesh(mesh)
    bm.free()

    obj.location = Vector(location)
    obj.data.materials.append(material)

    # Smooth shading
    for poly in mesh.polygons:
        poly.use_smooth = True

    # Subdivision for roundness
    sub = obj.modifiers.new("Subsurf", 'SUBSURF')
    sub.levels = 1
    sub.render_levels = 2

    return obj


def make_cylinder(name, radius, depth, location, material, rotation=(0, 0, 0), segments=16):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    link_to_tadeo(obj)

    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
                           segments=segments, radius1=radius, radius2=radius,
                           depth=depth)
    bm.to_mesh(mesh)
    bm.free()

    obj.location = Vector(location)
    obj.rotation_euler = tuple(math.radians(a) for a in rotation)
    obj.data.materials.append(material)

    for poly in mesh.polygons:
        poly.use_smooth = True

    sub = obj.modifiers.new("Subsurf", 'SUBSURF')
    sub.levels = 1
    sub.render_levels = 2

    return obj


def make_cone(name, radius, depth, location, material, rotation=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    link_to_tadeo(obj)

    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True,
                           segments=16, radius1=radius, radius2=0.0,
                           depth=depth)
    bm.to_mesh(mesh)
    bm.free()

    obj.location = Vector(location)
    obj.rotation_euler = tuple(math.radians(a) for a in rotation)
    obj.data.materials.append(material)

    for poly in mesh.polygons:
        poly.use_smooth = True

    return obj


# ══════════════════════════════════════════════════════════════════
# TADEO 3D CHARACTER — rubber-hose proportions with 3D volumes
# Origin at feet, Y-forward, Z-up
# Total height ~1.6m (head is ~40% of total = big head cartoon)
# ══════════════════════════════════════════════════════════════════

TADEO_POS = Vector((1.2, 0.5, 0))  # Same position as planb

# ── HEAD ───────────────────────────────────────────────────────
# Big sphere, slightly wider than tall
head = make_sphere("Tadeo3D_Head", 0.28, (0, 0, 1.35), MAT_BLACK, segments=32, rings=24)
head.scale = (1.1, 1.0, 0.95)  # Wider, slightly flatter

# Muzzle / snout — smaller sphere protruding forward-down
muzzle = make_sphere("Tadeo3D_Muzzle", 0.12, (0, -0.18, 1.28), MAT_BLACK, segments=20, rings=14)
muzzle.scale = (1.2, 1.0, 0.8)

# ── RACCOON MASK ───────────────────────────────────────────────
# Key identity feature: dark band across eyes, white surround.
# Must read RACCOON at thumbnail size — big, contrasty.

# White face base — large, covers most of the front face
face_white = make_sphere("Tadeo3D_FaceWhite", 0.26, (0, -0.15, 1.35), MAT_WHITE, segments=28, rings=18)
face_white.scale = (1.15, 0.5, 0.95)  # Wide oval covering forehead to muzzle

# Dark mask band across eyes — sits ON TOP of white face
mask_band = make_sphere("Tadeo3D_MaskBand", 0.24, (0, -0.19, 1.40), MAT_MASK_DARK, segments=24, rings=16)
mask_band.scale = (1.35, 0.35, 0.30)  # Wide, thin band across eyes

# White patches above (forehead highlight) and below (cheeks) the dark band
white_upper = make_sphere("Tadeo3D_WhiteUpper", 0.16, (0, -0.17, 1.50), MAT_WHITE, segments=20, rings=12)
white_upper.scale = (1.2, 0.4, 0.45)

# Lower white (cheeks/muzzle)
white_lower = make_sphere("Tadeo3D_WhiteLower", 0.16, (0, -0.22, 1.26), MAT_WHITE, segments=20, rings=12)
white_lower.scale = (1.2, 0.5, 0.45)

# ── EYES (visible pupils, NOT hollow black) ────────────────────
for side, sx in [("L", -0.11), ("R", 0.11)]:
    # Eye white
    eye_w = make_sphere(f"Tadeo3D_EyeWhite_{side}", 0.055, (sx, -0.26, 1.40), MAT_EYE_WHITE, segments=16, rings=12)
    eye_w.scale = (0.9, 0.5, 1.1)
    # Pupil (small dark sphere in front of white)
    pupil = make_sphere(f"Tadeo3D_Pupil_{side}", 0.03, (sx, -0.30, 1.40), MAT_PUPIL, segments=12, rings=8)
    pupil.scale = (0.8, 0.5, 1.0)

# ── NOSE ───────────────────────────────────────────────────────
nose = make_sphere("Tadeo3D_Nose", 0.04, (0, -0.28, 1.30), MAT_NOSE, segments=12, rings=8)
nose.scale = (1.2, 0.8, 0.8)

# ── EARS (triangular with lighter inner) ───────────────────────
for side, sx in [("L", -0.20), ("R", 0.20)]:
    # Outer ear (dark)
    ear = make_cone(f"Tadeo3D_Ear_{side}", 0.07, 0.16, (sx, -0.03, 1.60), MAT_BLACK, rotation=(15, 0, -20 * (1 if sx < 0 else -1)))
    # Inner ear (lighter)
    ear_in = make_cone(f"Tadeo3D_EarInner_{side}", 0.04, 0.10, (sx, -0.05, 1.60), MAT_EAR_INNER, rotation=(15, 0, -20 * (1 if sx < 0 else -1)))

# ── MOUTH (small open O for expression) ────────────────────────
mouth = make_sphere("Tadeo3D_Mouth", 0.025, (0, -0.27, 1.23), MAT_PUPIL, segments=10, rings=8)
mouth.scale = (1.2, 0.5, 0.8)

# ── TORSO (barrel body) ───────────────────────────────────────
torso = make_sphere("Tadeo3D_Torso", 0.22, (0, 0, 0.90), MAT_BLACK, segments=24, rings=16)
torso.scale = (1.0, 0.85, 1.4)  # Tall barrel

# Belly patch (front, lighter)
belly = make_sphere("Tadeo3D_Belly", 0.15, (0, -0.12, 0.88), MAT_BELLY, segments=20, rings=14)
belly.scale = (0.75, 0.4, 1.2)

# ── ARMS (capsule = cylinder + sphere ends) ────────────────────
for side, sx, mat in [("R", 0.25, MAT_BLACK), ("L", -0.25, MAT_GREY)]:
    # Upper arm
    arm_upper = make_cylinder(f"Tadeo3D_ArmUpper_{side}", 0.055, 0.22,
                              (sx, 0, 1.00), mat, rotation=(0, 0, 15 * (-1 if sx > 0 else 1)))
    # Forearm
    arm_lower = make_cylinder(f"Tadeo3D_ArmLower_{side}", 0.05, 0.20,
                              (sx * 1.15, 0, 0.78), mat, rotation=(0, 0, 5 * (-1 if sx > 0 else 1)))
    # Shoulder ball
    shoulder = make_sphere(f"Tadeo3D_Shoulder_{side}", 0.065, (sx, 0, 1.08), mat, segments=14, rings=10)

    # GLOVE — oversized, 4-finger look with sphere + small bumps
    glove_base = make_sphere(f"Tadeo3D_Glove_{side}", 0.10, (sx * 1.2, 0, 0.62), MAT_GLOVE, segments=20, rings=14)
    glove_base.scale = (1.1, 0.9, 0.85)
    # Thumb bump
    thumb = make_sphere(f"Tadeo3D_Thumb_{side}", 0.04,
                        (sx * 1.2 + (0.06 if sx > 0 else -0.06), -0.04, 0.60), MAT_GLOVE, segments=10, rings=8)
    # 3 finger bumps on top
    for fi in range(3):
        angle = -0.3 + fi * 0.3
        fx = sx * 1.2 + 0.05 * math.sin(angle)
        fz = 0.70 + 0.02 * math.cos(angle)
        finger = make_sphere(f"Tadeo3D_Finger{fi}_{side}", 0.03,
                             (fx, -0.03, fz), MAT_GLOVE, segments=8, rings=6)

# ── LEGS (short + big feet) ───────────────────────────────────
for side, sx, mat in [("R", 0.10, MAT_BLACK), ("L", -0.10, MAT_GREY)]:
    # Thigh
    thigh = make_cylinder(f"Tadeo3D_Thigh_{side}", 0.065, 0.20,
                          (sx, 0, 0.58), mat, rotation=(0, 0, 0))
    # Shin
    shin = make_cylinder(f"Tadeo3D_Shin_{side}", 0.055, 0.22,
                         (sx, 0, 0.35), mat, rotation=(0, 0, 0))
    # Knee ball
    knee = make_sphere(f"Tadeo3D_Knee_{side}", 0.06, (sx, 0, 0.47), mat, segments=12, rings=8)

    # Foot — big, elongated sphere, planted on ground (Z=0.04 so bottom touches Z≈0)
    foot = make_sphere(f"Tadeo3D_Foot_{side}", 0.08, (sx, -0.06, 0.04), mat, segments=16, rings=10)
    foot.scale = (1.0, 1.8, 0.5)  # Long front-to-back, flat

# ── TAIL (thick tube, 6 segments, alternating bands) ──────────
TAIL_SEGS = 6
tail_parts = []
for i in range(TAIL_SEGS):
    t = i / (TAIL_SEGS - 1)
    # Curve the tail backward and upward
    tx = -0.18 - 0.12 * t
    ty = 0.10 + 0.20 * t
    tz = 0.72 + 0.12 * math.sin(t * math.pi * 0.8)
    radius = 0.055 - i * 0.004  # Taper
    tmat = MAT_TAIL_DARK if (i % 2 == 0) else MAT_TAIL_LIGHT

    seg = make_sphere(f"Tadeo3D_Tail_{i}", radius, (tx, ty, tz), tmat, segments=12, rings=8)
    seg.scale = (1.0, 1.0, 1.3)  # Slightly elongated
    tail_parts.append(seg)

# Tail tip — small sphere
tip = make_sphere("Tadeo3D_TailTip", 0.035, (-0.30, 0.30, 0.82), MAT_TAIL_LIGHT, segments=10, rings=8)
tail_parts.append(tip)

print(f"[3D] Character mesh built: {len(tadeo_col.objects)} objects")


# ══════════════════════════════════════════════════════════════════
# ARMATURE
# ══════════════════════════════════════════════════════════════════
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.object.armature_add(location=TADEO_POS)
rig = bpy.context.active_object
rig.name = "Tadeo3D_Rig"
rig.data.name = "Tadeo3D_Armature"
link_to_tadeo(rig)

bpy.ops.object.mode_set(mode='EDIT')
arm = rig.data

# Remove default bone
for b in list(arm.edit_bones):
    arm.edit_bones.remove(b)

def add_bone(name, head, tail, parent=None, connect=False, roll=0):
    b = arm.edit_bones.new(name)
    b.head = Vector(head)
    b.tail = Vector(tail)
    b.roll = roll
    if parent:
        b.parent = arm.edit_bones.get(parent)
        b.use_connect = connect
    return b

# Spine chain
add_bone("Root",    (0, 0, 0.55),  (0, 0, 0.72))
add_bone("Spine",   (0, 0, 0.72),  (0, 0, 0.90), "Root", True)
add_bone("Chest",   (0, 0, 0.90),  (0, 0, 1.08), "Spine", True)
add_bone("Neck",    (0, 0, 1.08),  (0, 0, 1.18), "Chest", True)
add_bone("Head",    (0, 0, 1.18),  (0, 0, 1.55), "Neck", True)

# Arms — anatomical pivot: shoulder → elbow → wrist
for side, sx, sign in [("R", 0.25, 1), ("L", -0.25, -1)]:
    add_bone(f"Shoulder_{side}", (sx * 0.6, 0, 1.08), (sx, 0, 1.05), "Chest")
    add_bone(f"UpperArm_{side}", (sx, 0, 1.05),       (sx * 1.1, 0, 0.82), f"Shoulder_{side}", True)
    add_bone(f"ForeArm_{side}",  (sx * 1.1, 0, 0.82), (sx * 1.2, 0, 0.62), f"UpperArm_{side}", True)
    add_bone(f"Hand_{side}",     (sx * 1.2, 0, 0.62), (sx * 1.2, 0, 0.52), f"ForeArm_{side}", True)

# Legs — hip → knee → ankle → toe
for side, sx in [("R", 0.10), ("L", -0.10)]:
    add_bone(f"Hip_{side}",   (sx, 0, 0.58), (sx, 0, 0.47), "Root")
    add_bone(f"Knee_{side}",  (sx, 0, 0.47), (sx, 0, 0.24), f"Hip_{side}", True)
    add_bone(f"Ankle_{side}", (sx, 0, 0.24), (sx, -0.06, 0.04), f"Knee_{side}", True)
    add_bone(f"Toe_{side}",   (sx, -0.06, 0.04), (sx, -0.12, 0.02), f"Ankle_{side}", True)

# Tail — 6 bones chain
prev = "Root"
for i in range(TAIL_SEGS):
    t = i / (TAIL_SEGS - 1)
    t_next = (i + 1) / (TAIL_SEGS - 1) if i < TAIL_SEGS - 1 else t + 1.0 / (TAIL_SEGS - 1)
    tx = -0.18 - 0.12 * t
    ty = 0.10 + 0.20 * t
    tz = 0.72 + 0.12 * math.sin(t * math.pi * 0.8)
    tx2 = -0.18 - 0.12 * t_next
    ty2 = 0.10 + 0.20 * t_next
    tz2 = 0.72 + 0.12 * math.sin(t_next * math.pi * 0.8)
    add_bone(f"Tail_{i}", (tx, ty, tz), (tx2, ty2, tz2), prev, connect=(i > 0))
    prev = f"Tail_{i}"

bpy.ops.object.mode_set(mode='OBJECT')
print(f"[3D] Armature built: {len(rig.data.bones)} bones")


# ══════════════════════════════════════════════════════════════════
# PARENT MESH TO ARMATURE via vertex groups
# ══════════════════════════════════════════════════════════════════

# Map: object name prefix → bone name
BONE_MAP = {
    # Head
    "Tadeo3D_Head": "Head", "Tadeo3D_Muzzle": "Head",
    "Tadeo3D_FaceWhite": "Head",
    "Tadeo3D_MaskBand": "Head", "Tadeo3D_WhiteUpper": "Head",
    "Tadeo3D_WhiteLower": "Head",
    "Tadeo3D_EyeWhite_L": "Head", "Tadeo3D_EyeWhite_R": "Head",
    "Tadeo3D_Pupil_L": "Head", "Tadeo3D_Pupil_R": "Head",
    "Tadeo3D_Nose": "Head", "Tadeo3D_Mouth": "Head",
    "Tadeo3D_Ear_L": "Head", "Tadeo3D_Ear_R": "Head",
    "Tadeo3D_EarInner_L": "Head", "Tadeo3D_EarInner_R": "Head",

    # Torso
    "Tadeo3D_Torso": "Chest", "Tadeo3D_Belly": "Chest",

    # Right arm
    "Tadeo3D_Shoulder_R": "Shoulder_R",
    "Tadeo3D_ArmUpper_R": "UpperArm_R",
    "Tadeo3D_ArmLower_R": "ForeArm_R",
    "Tadeo3D_Glove_R": "Hand_R",
    "Tadeo3D_Thumb_R": "Hand_R",
    "Tadeo3D_Finger0_R": "Hand_R",
    "Tadeo3D_Finger1_R": "Hand_R",
    "Tadeo3D_Finger2_R": "Hand_R",

    # Left arm
    "Tadeo3D_Shoulder_L": "Shoulder_L",
    "Tadeo3D_ArmUpper_L": "UpperArm_L",
    "Tadeo3D_ArmLower_L": "ForeArm_L",
    "Tadeo3D_Glove_L": "Hand_L",
    "Tadeo3D_Thumb_L": "Hand_L",
    "Tadeo3D_Finger0_L": "Hand_L",
    "Tadeo3D_Finger1_L": "Hand_L",
    "Tadeo3D_Finger2_L": "Hand_L",

    # Right leg
    "Tadeo3D_Thigh_R": "Hip_R",
    "Tadeo3D_Shin_R": "Knee_R",
    "Tadeo3D_Knee_R": "Knee_R",
    "Tadeo3D_Foot_R": "Ankle_R",

    # Left leg
    "Tadeo3D_Thigh_L": "Hip_L",
    "Tadeo3D_Shin_L": "Knee_L",
    "Tadeo3D_Knee_L": "Knee_L",
    "Tadeo3D_Foot_L": "Ankle_L",
}

# Tail segments
for i in range(TAIL_SEGS):
    BONE_MAP[f"Tadeo3D_Tail_{i}"] = f"Tail_{i}"
BONE_MAP["Tadeo3D_TailTip"] = f"Tail_{TAIL_SEGS - 1}"

parented = 0
for obj_name, bone_name in BONE_MAP.items():
    obj = bpy.data.objects.get(obj_name)
    if not obj:
        print(f"  [WARN] Missing mesh: {obj_name}")
        continue

    # Move to character position (offset by TADEO_POS since rig is there)
    # Actually, objects are at local coords — we need them relative to armature
    # Parent with armature deform
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')

    obj.parent = rig
    mod = obj.modifiers.new("Armature", 'ARMATURE')
    mod.object = rig
    parented += 1

print(f"[3D] Parented {parented} meshes to armature")


# ══════════════════════════════════════════════════════════════════
# CAMERA — centered on Tadeo, 9:16, nothing cropped
# ══════════════════════════════════════════════════════════════════
cam = scene.camera
if not cam:
    bpy.ops.object.camera_add(location=(0, 0, 0))
    cam = bpy.context.active_object
    scene.camera = cam

if cam.animation_data:
    cam.animation_data_clear()

# Camera: pull back enough so head+ears never crop, center on belly
cam.location = (TADEO_POS.x, TADEO_POS.y - 3.2, TADEO_POS.z + 0.75)
cam.rotation_euler = (math.radians(84), 0, 0)
cam.data.lens = 35  # Wider lens for safe framing
cam.data.sensor_width = 36

# Add a Tadeo-specific key light (warm, from farola direction)
existing_key = bpy.data.objects.get("TadeoKeyLight")
if existing_key:
    bpy.data.objects.remove(existing_key, do_unlink=True)

bpy.ops.object.light_add(type='AREA', location=(TADEO_POS.x - 1.0, TADEO_POS.y - 1.5, TADEO_POS.z + 3.5))
key_light = bpy.context.active_object
key_light.name = "TadeoKeyLight"
key_light.data.energy = 600
key_light.data.color = (1.0, 0.92, 0.75)  # Warm farola
key_light.data.size = 2.0
key_light.rotation_euler = (math.radians(-55), math.radians(-15), 0)

# Rim light from behind
existing_rim = bpy.data.objects.get("TadeoRimLight")
if existing_rim:
    bpy.data.objects.remove(existing_rim, do_unlink=True)

bpy.ops.object.light_add(type='SPOT', location=(TADEO_POS.x + 0.5, TADEO_POS.y + 2.0, TADEO_POS.z + 3.0))
rim_light = bpy.context.active_object
rim_light.name = "TadeoRimLight"
rim_light.data.energy = 1000
rim_light.data.color = (0.85, 0.90, 1.0)
rim_light.data.spot_size = math.radians(50)
rim_light.rotation_euler = (math.radians(-50), 0, 0)


# ══════════════════════════════════════════════════════════════════
# SAVE
# ══════════════════════════════════════════════════════════════════
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print(f"[3D] Saved: {OUT_BLEND}")

# ── Test render ────────────────────────────────────────────────
import time
scene.render.resolution_percentage = 50
scene.frame_set(1)
test_path = os.path.join(EVIDENCE_DIR, "tadeo3d_test.png")
scene.render.filepath = test_path
t0 = time.time()
bpy.ops.render.render(write_still=True)
elapsed = time.time() - t0
print(f"[3D] Test render: {test_path} ({elapsed:.1f}s)")
