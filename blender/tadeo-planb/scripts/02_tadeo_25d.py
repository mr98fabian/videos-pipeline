"""
Build Tadeo 2.5D: flat planes with toon materials, FK armature.
Rubber-hose raccoon: big head, white gloves, thick striped tail.
Loads into the alley scene and places Tadeo in front of ATM.

Materials: #000000 body, #FFFFFF gloves/face mask, #555555 far limbs.
Contour: Freestyle or solidify modifier for ink outline.
"""
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)))
BLEND_PATH = os.path.join(OUT_DIR, "alley_scene.blend")
EVIDENCE_DIR = os.path.join(OUT_DIR, "evidencia")

# ── Load the alley scene ─────────────────────────────────────
bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene

# ── Materials ────────────────────────────────────────────────
def toon_mat(name, color_val, alpha=1.0):
    """Flat toon material — Principled BSDF, fully matte, responds to scene light."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (color_val, color_val, color_val, 1)
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    bsdf.inputs["Metallic"].default_value = 0.0
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    return mat

mat_body = toon_mat("TadeoBody", 0.02)         # near-black body
mat_white = toon_mat("TadeoWhite", 0.95)        # white face mask + gloves
mat_grey = toon_mat("TadeoGrey", 0.33)          # #555555 far limbs
mat_tail_dark = toon_mat("TadeoTailDark", 0.02) # black tail bands
mat_tail_light = toon_mat("TadeoTailLight", 0.5) # grey tail bands
mat_eye = toon_mat("TadeoEye", 0.0)             # pure black eyes
mat_nose = toon_mat("TadeoNose", 0.15)          # dark nose

# ── Build Tadeo as flat mesh pieces ──────────────────────────
# Character proportions (rubber-hose): ~2.5 heads tall
# Total height ~1.6m, head diameter ~0.64m
# Position: in front of ATM, facing camera-left

TADEO_ORIGIN = Vector((1.2, 0.5, 0))  # in the alley, near ATM
PLANE_DEPTH = 0.01  # very thin for 2.5D look

def make_flat_piece(name, verts_2d, material, z_offset=0, thickness=PLANE_DEPTH):
    """Create a flat mesh piece from 2D vertices (x, z), extruded slightly for thickness."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    # Create front face from verts
    bm_verts = []
    for x, z in verts_2d:
        bm_verts.append(bm.verts.new((x, 0, z + z_offset)))

    if len(bm_verts) >= 3:
        bm.faces.new(bm_verts)

    # Extrude for thickness
    bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    for v in bm.verts:
        if v.co.y == 0 and not any(f for f in v.link_faces if len(f.verts) > 3):
            pass
    # Move extruded verts
    extruded_verts = [v for v in bm.verts if abs(v.co.y) < 0.001]
    # Actually let's just use solidify modifier instead
    bm.to_mesh(mesh)
    bm.free()

    # Solidify for thickness
    sol = obj.modifiers.new("Solidify", 'SOLIDIFY')
    sol.thickness = thickness
    sol.offset = 0

    # Ink outline via solidify (flip normals for outline)
    outline = obj.modifiers.new("Outline", 'SOLIDIFY')
    outline.thickness = 0.008
    outline.offset = 1.0
    outline.use_flip_normals = True
    outline_mat = toon_mat("Outline_" + name, 0.0)
    obj.data.materials.append(material)
    obj.data.materials.append(outline_mat)
    outline.material_offset = 1

    obj.location = TADEO_ORIGIN

    return obj

# ── HEAD (big circle-ish, ~0.64m diameter) ───────────────────
def circle_verts(cx, cz, r, segments=24):
    """Generate circle vertices."""
    verts = []
    for i in range(segments):
        angle = 2 * math.pi * i / segments
        verts.append((cx + r * math.cos(angle), cz + r * math.sin(angle)))
    return verts

# Head shape: slightly wider than tall (raccoon)
head_verts = []
for i in range(32):
    angle = 2 * math.pi * i / 32
    rx = 0.32 * (1 + 0.1 * math.cos(2 * angle))  # slightly wider
    rz = 0.30
    head_verts.append((rx * math.cos(angle), 1.3 + rz * math.sin(angle)))

head = make_flat_piece("Tadeo_Head", head_verts, mat_body)

# Face mask (white raccoon mask)
mask_verts = []
for i in range(24):
    angle = 2 * math.pi * i / 24
    rx = 0.22
    rz = 0.18
    mask_verts.append((rx * math.cos(angle), 1.32 + rz * math.sin(angle)))
face_mask = make_flat_piece("Tadeo_FaceMask", mask_verts, mat_white, z_offset=0)
face_mask.location = TADEO_ORIGIN + Vector((0, -0.012, 0))  # slightly in front

# Eyes (two black circles)
for side, sx in [("L", -0.1), ("R", 0.1)]:
    eye_verts = circle_verts(sx, 1.35, 0.06, 16)
    eye = make_flat_piece(f"Tadeo_Eye_{side}", eye_verts, mat_eye)
    eye.location = TADEO_ORIGIN + Vector((0, -0.015, 0))

# Nose (small dark triangle/circle at center)
nose_verts = circle_verts(0, 1.28, 0.035, 12)
nose = make_flat_piece("Tadeo_Nose", nose_verts, mat_nose)
nose.location = TADEO_ORIGIN + Vector((0, -0.016, 0))

# Ears (two triangular)
for side, sx in [("L", -0.25), ("R", 0.25)]:
    ear_verts = [
        (sx - 0.06, 1.55),
        (sx + 0.06, 1.55),
        (sx, 1.72),
    ]
    ear = make_flat_piece(f"Tadeo_Ear_{side}", ear_verts, mat_body)

# Mouth (small curve — surprise expression = open O)
mouth_verts = circle_verts(0, 1.22, 0.04, 12)
mouth = make_flat_piece("Tadeo_Mouth", mouth_verts, mat_eye)
mouth.location = TADEO_ORIGIN + Vector((0, -0.016, 0))

# ── TORSO ────────────────────────────────────────────────────
torso_verts = [
    (-0.18, 1.0),   # top-left (shoulder)
    (0.18, 1.0),    # top-right
    (0.15, 0.55),   # bottom-right (hip)
    (-0.15, 0.55),  # bottom-left
]
torso = make_flat_piece("Tadeo_Torso", torso_verts, mat_body)

# Belly patch (lighter)
belly_verts = [
    (-0.08, 0.95),
    (0.08, 0.95),
    (0.06, 0.6),
    (-0.06, 0.6),
]
belly = make_flat_piece("Tadeo_Belly", belly_verts, mat_grey)
belly.location = TADEO_ORIGIN + Vector((0, -0.012, 0))

# ── ARMS (rubber-hose tubes) ────────────────────────────────
# Right arm (near camera) - black
arm_r_upper = [
    (0.18, 1.0), (0.25, 1.0),
    (0.28, 0.78), (0.20, 0.78),
]
arm_ru = make_flat_piece("Tadeo_ArmR_Upper", arm_r_upper, mat_body)

arm_r_lower = [
    (0.20, 0.78), (0.28, 0.78),
    (0.30, 0.55), (0.22, 0.55),
]
arm_rl = make_flat_piece("Tadeo_ArmR_Lower", arm_r_lower, mat_body)

# Left arm (far from camera) - grey #555555
arm_l_upper = [
    (-0.25, 1.0), (-0.18, 1.0),
    (-0.20, 0.78), (-0.28, 0.78),
]
arm_lu = make_flat_piece("Tadeo_ArmL_Upper", arm_l_upper, mat_grey)

arm_l_lower = [
    (-0.28, 0.78), (-0.20, 0.78),
    (-0.22, 0.55), (-0.30, 0.55),
]
arm_ll = make_flat_piece("Tadeo_ArmL_Lower", arm_l_lower, mat_grey)

# ── GLOVES (white, big, never deform) ───────────────────────
for side, sx, mat in [("R", 0.26, mat_white), ("L", -0.26, mat_white)]:
    glove_verts = circle_verts(sx, 0.50, 0.08, 16)
    glove = make_flat_piece(f"Tadeo_Glove_{side}", glove_verts, mat)
    if side == "L":
        # Far glove is grey
        pass  # keep white for readability

# ── LEGS ─────────────────────────────────────────────────────
# Right leg (near)
leg_r_upper = [
    (0.02, 0.55), (0.14, 0.55),
    (0.13, 0.30), (0.03, 0.30),
]
leg_ru = make_flat_piece("Tadeo_LegR_Upper", leg_r_upper, mat_body)

leg_r_lower = [
    (0.03, 0.30), (0.13, 0.30),
    (0.12, 0.05), (0.04, 0.05),
]
leg_rl = make_flat_piece("Tadeo_LegR_Lower", leg_r_lower, mat_body)

# Left leg (far) - grey
leg_l_upper = [
    (-0.14, 0.55), (-0.02, 0.55),
    (-0.03, 0.30), (-0.13, 0.30),
]
leg_lu = make_flat_piece("Tadeo_LegL_Upper", leg_l_upper, mat_grey)

leg_l_lower = [
    (-0.13, 0.30), (-0.03, 0.30),
    (-0.04, 0.05), (-0.12, 0.05),
]
leg_ll = make_flat_piece("Tadeo_LegL_Lower", leg_l_lower, mat_grey)

# ── FEET (simple rounded) ───────────────────────────────────
for side, sx, mat_f in [("R", 0.08, mat_body), ("L", -0.08, mat_grey)]:
    foot_verts = [
        (sx - 0.06, 0.05),
        (sx + 0.08, 0.05),
        (sx + 0.10, 0.0),
        (sx - 0.04, 0.0),
    ]
    foot = make_flat_piece(f"Tadeo_Foot_{side}", foot_verts, mat_f)

# ── TAIL (6 segments, alternating black/grey stripes) ────────
tail_segments = []
tail_base_x = -0.12
for i in range(6):
    seg_z_bottom = 0.55 + i * 0.08
    seg_z_top = seg_z_bottom + 0.08
    # Tail curves outward and up from the hip
    offset_x = -0.05 * (i + 1) + 0.02 * (i * i / 5)
    seg_width = 0.06 - i * 0.003  # slightly thinner at tip

    seg_verts = [
        (tail_base_x + offset_x - seg_width, seg_z_bottom),
        (tail_base_x + offset_x + seg_width, seg_z_bottom),
        (tail_base_x + offset_x + seg_width - 0.005, seg_z_top),
        (tail_base_x + offset_x - seg_width + 0.005, seg_z_top),
    ]

    mat_seg = mat_tail_dark if i % 2 == 0 else mat_tail_light
    seg = make_flat_piece(f"Tadeo_Tail_{i}", seg_verts, mat_seg)
    # Place tail slightly behind
    seg.location = TADEO_ORIGIN + Vector((0, 0.015, 0))
    tail_segments.append(seg)

# ── CHEEK piece (separate, stops at arm edge) ────────────────
cheek_r_verts = circle_verts(0.15, 1.25, 0.05, 12)
cheek_r = make_flat_piece("Tadeo_Cheek_R", cheek_r_verts, mat_white)
cheek_r.location = TADEO_ORIGIN + Vector((0, -0.013, 0))

cheek_l_verts = circle_verts(-0.15, 1.25, 0.05, 12)
cheek_l = make_flat_piece("Tadeo_Cheek_L", cheek_l_verts, mat_white)
cheek_l.location = TADEO_ORIGIN + Vector((0, -0.013, 0))

# ── ARMATURE (FK rig) ────────────────────────────────────────
bpy.ops.object.armature_add(location=TADEO_ORIGIN)
armature_obj = bpy.context.active_object
armature_obj.name = "Tadeo_Rig"
armature = armature_obj.data
armature.name = "Tadeo_Armature"

bpy.ops.object.mode_set(mode='EDIT')

# Remove default bone
for b in armature.edit_bones:
    armature.edit_bones.remove(b)

def add_bone(name, head, tail, parent_name=None, roll=0):
    b = armature.edit_bones.new(name)
    b.head = Vector(head)
    b.tail = Vector(tail)
    b.roll = roll
    if parent_name:
        b.parent = armature.edit_bones[parent_name]
        b.use_connect = False
    return b

# Spine
add_bone("Root", (0, 0, 0.55), (0, 0, 0.75))
add_bone("Spine", (0, 0, 0.75), (0, 0, 1.0), "Root")
add_bone("Neck", (0, 0, 1.0), (0, 0, 1.15), "Spine")
add_bone("Head", (0, 0, 1.15), (0, 0, 1.5), "Neck")

# Right arm chain
add_bone("Shoulder_R", (0.18, 0, 1.0), (0.24, 0, 0.98), "Spine")
add_bone("UpperArm_R", (0.24, 0, 0.98), (0.26, 0, 0.78), "Shoulder_R")
add_bone("LowerArm_R", (0.26, 0, 0.78), (0.28, 0, 0.55), "UpperArm_R")
add_bone("Glove_R", (0.28, 0, 0.55), (0.28, 0, 0.45), "LowerArm_R")

# Left arm chain
add_bone("Shoulder_L", (-0.18, 0, 1.0), (-0.24, 0, 0.98), "Spine")
add_bone("UpperArm_L", (-0.24, 0, 0.98), (-0.26, 0, 0.78), "Shoulder_L")
add_bone("LowerArm_L", (-0.26, 0, 0.78), (-0.28, 0, 0.55), "UpperArm_L")
add_bone("Glove_L", (-0.28, 0, 0.55), (-0.28, 0, 0.45), "LowerArm_L")

# Right leg chain
add_bone("UpperLeg_R", (0.08, 0, 0.55), (0.08, 0, 0.30), "Root")
add_bone("LowerLeg_R", (0.08, 0, 0.30), (0.08, 0, 0.05), "UpperLeg_R")
add_bone("Foot_R", (0.08, 0, 0.05), (0.08, 0, 0.0), "LowerLeg_R")

# Left leg chain
add_bone("UpperLeg_L", (-0.08, 0, 0.55), (-0.08, 0, 0.30), "Root")
add_bone("LowerLeg_L", (-0.08, 0, 0.30), (-0.08, 0, 0.05), "UpperLeg_L")
add_bone("Foot_L", (-0.08, 0, 0.05), (-0.08, 0, 0.0), "LowerLeg_L")

# Tail chain (6 bones)
prev_tail = "Root"
for i in range(6):
    z_base = 0.55 + i * 0.08
    offset_x = -0.05 * (i + 1) + 0.02 * (i * i / 5)
    bone_name = f"Tail_{i}"
    add_bone(bone_name,
             (-0.12 + offset_x, 0, z_base),
             (-0.12 + offset_x - 0.03, 0, z_base + 0.08),
             prev_tail)
    prev_tail = bone_name

bpy.ops.object.mode_set(mode='OBJECT')

# ── Parent mesh pieces to armature with vertex groups ────────
# Map piece names to bone names
piece_bone_map = {
    "Tadeo_Head": "Head",
    "Tadeo_FaceMask": "Head",
    "Tadeo_Eye_L": "Head",
    "Tadeo_Eye_R": "Head",
    "Tadeo_Nose": "Head",
    "Tadeo_Ear_L": "Head",
    "Tadeo_Ear_R": "Head",
    "Tadeo_Mouth": "Head",
    "Tadeo_Cheek_R": "Head",
    "Tadeo_Cheek_L": "Head",
    "Tadeo_Torso": "Spine",
    "Tadeo_Belly": "Spine",
    "Tadeo_ArmR_Upper": "UpperArm_R",
    "Tadeo_ArmR_Lower": "LowerArm_R",
    "Tadeo_ArmL_Upper": "UpperArm_L",
    "Tadeo_ArmL_Lower": "LowerArm_L",
    "Tadeo_Glove_R": "Glove_R",
    "Tadeo_Glove_L": "Glove_L",
    "Tadeo_LegR_Upper": "UpperLeg_R",
    "Tadeo_LegR_Lower": "LowerLeg_R",
    "Tadeo_LegL_Upper": "UpperLeg_L",
    "Tadeo_LegL_Lower": "LowerLeg_L",
    "Tadeo_Foot_R": "Foot_R",
    "Tadeo_Foot_L": "Foot_L",
}

# Add tail segments
for i in range(6):
    piece_bone_map[f"Tadeo_Tail_{i}"] = f"Tail_{i}"

for piece_name, bone_name in piece_bone_map.items():
    obj = bpy.data.objects.get(piece_name)
    if obj is None:
        print(f"[WARN] Missing piece: {piece_name}")
        continue

    # Create vertex group for the bone
    vg = obj.vertex_groups.new(name=bone_name)
    # Assign all vertices to that group
    vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')

    # Parent to armature
    obj.parent = armature_obj
    mod = obj.modifiers.new("Armature", 'ARMATURE')
    mod.object = armature_obj

print("[TADEO] Character built with", len(piece_bone_map), "pieces")

# ── Save ─────────────────────────────────────────────────────
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print(f"[TADEO] Saved: {BLEND_PATH}")

# ── Add key light on Tadeo (from camera-left, above) ─────────
bpy.ops.object.light_add(type='AREA', location=(0.0, -0.5, 2.5))
key = bpy.context.active_object
key.name = "TadeoKeyLight"
key.data.energy = 400
key.data.color = (1.0, 0.95, 0.85)
key.data.size = 1.5
key.rotation_euler = (math.radians(-50), math.radians(15), 0)

# ── Test render with Tadeo ───────────────────────────────────
import time
scene.render.resolution_percentage = 50
scene.frame_set(60)

# Adjust camera to frame Tadeo at 60-80% height
cam = scene.camera
cam.location = (1.0, -1.8, 0.85)
cam.rotation_euler = (math.radians(85), 0, math.radians(5))
cam.data.lens = 35

test_path = os.path.join(EVIDENCE_DIR, "tadeo_in_alley.png")
scene.render.filepath = test_path
scene.render.image_settings.file_format = 'PNG'

t0 = time.time()
bpy.ops.render.render(write_still=True)
elapsed = time.time() - t0
print(f"[TADEO] Test render: {test_path} in {elapsed:.2f}s")
