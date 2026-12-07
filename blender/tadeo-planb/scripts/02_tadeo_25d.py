"""
Session 2: Tadeo 2.5D — corrected.
Fixes vs S1:
  1. Emission materials (shadeless) — character color independent of scene lighting
  2. Arms as single rigid piece per side (tube+glove on ONE shoulder bone)
  3. Camera centered on Tadeo, nothing cropped
  4. Bigger gloves, thicker tail separated from leg
  5. AgX Medium High Contrast (not High Contrast — crushed whites)
"""
import bpy
import bmesh
import math
import os
from mathutils import Vector

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)))
BLEND_PATH = os.path.join(OUT_DIR, "alley_scene.blend")
EVIDENCE_DIR = os.path.join(OUT_DIR, "evidencia")
os.makedirs(EVIDENCE_DIR, exist_ok=True)

# ── Load the alley scene ─────────────────────────────────────
bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene

# ── Fix: AgX High Contrast crushed whites ─────────────────────
scene.view_settings.look = 'AgX - Medium High Contrast'

# ══════════════════════════════════════════════════════════════
# SHADELESS MATERIALS — Emission only, locked color values
# Scene light creates rim/shadow on the FLOOR, not on the character
# ══════════════════════════════════════════════════════════════
def shadeless_mat(name, r, g, b, strength=1.0):
    """Pure emission — exact color regardless of scene lighting."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    for n in list(nodes):
        nodes.remove(n)
    output = nodes.new('ShaderNodeOutputMaterial')
    emission = nodes.new('ShaderNodeEmission')
    emission.inputs["Color"].default_value = (r, g, b, 1)
    emission.inputs["Strength"].default_value = strength
    links.new(emission.outputs["Emission"], output.inputs["Surface"])
    return mat

# Locked values — strength >1 on whites to punch through AgX tonemapping
mat_body     = shadeless_mat("TadeoBody",      0.0,  0.0,  0.0,  1.0)   # #000000
mat_white    = shadeless_mat("TadeoWhite",     1.0,  1.0,  1.0,  10.0)  # #FFFFFF — strength 10 to punch through AgX tonemapping
mat_grey     = shadeless_mat("TadeoGrey",      0.33, 0.33, 0.33, 2.0)   # #555555 far limbs
mat_belly    = shadeless_mat("TadeoBelly",     0.30, 0.30, 0.30, 2.0)   # lighter than body
mat_tail_dk  = shadeless_mat("TadeoTailDark",  0.0,  0.0,  0.0,  1.0)   # black bands
mat_tail_lt  = shadeless_mat("TadeoTailLight", 0.45, 0.45, 0.45, 1.5)   # grey bands
mat_eye      = shadeless_mat("TadeoEye",       0.0,  0.0,  0.0,  1.0)
mat_nose     = shadeless_mat("TadeoNose",      0.12, 0.12, 0.12, 1.0)
mat_outline  = shadeless_mat("TadeoOutline",   0.0,  0.0,  0.0,  1.0)   # ink outline

# ══════════════════════════════════════════════════════════════
# BUILD TADEO — flat mesh pieces with solidify outlines
# ══════════════════════════════════════════════════════════════
TADEO_ORIGIN = Vector((1.2, 0.5, 0))
PLANE_DEPTH = 0.01

def make_flat_piece(name, verts_2d, material, z_offset=0, outline=True):
    """Flat mesh from 2D verts (x, z), solidified + optional ink outline."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    bm_verts = [bm.verts.new((x, 0, z + z_offset)) for x, z in verts_2d]
    if len(bm_verts) >= 3:
        bm.faces.new(bm_verts)
    bm.to_mesh(mesh)
    bm.free()

    # Thickness
    sol = obj.modifiers.new("Solidify", 'SOLIDIFY')
    sol.thickness = PLANE_DEPTH
    sol.offset = 0

    obj.data.materials.append(material)

    # Ink outline (solidify + flip normals) — SKIP on white/light pieces
    # because the black outline shell covers the emission face from front
    if outline:
        ol = obj.modifiers.new("Outline", 'SOLIDIFY')
        ol.thickness = 0.008
        ol.offset = 1.0
        ol.use_flip_normals = True
        obj.data.materials.append(mat_outline)
        ol.material_offset = 1

    return obj

def circle_verts(cx, cz, r, segments=24):
    return [(cx + r * math.cos(2 * math.pi * i / segments),
             cz + r * math.sin(2 * math.pi * i / segments))
            for i in range(segments)]

# ── HEAD (big, rubber-hose: ~0.64m wide) ─────────────────────
head_verts = []
for i in range(32):
    angle = 2 * math.pi * i / 32
    rx = 0.32 * (1 + 0.1 * math.cos(2 * angle))
    rz = 0.30
    head_verts.append((rx * math.cos(angle), 1.3 + rz * math.sin(angle)))
make_flat_piece("Tadeo_Head", head_verts, mat_body)

# Face mask (white raccoon mask)
mask_verts = []
for i in range(24):
    angle = 2 * math.pi * i / 24
    mask_verts.append((0.22 * math.cos(angle), 1.32 + 0.18 * math.sin(angle)))
fm = make_flat_piece("Tadeo_FaceMask", mask_verts, mat_white, outline=False)
fm.location = Vector((0, -0.012, 0))

# Eyes (black)
for side, sx in [("L", -0.1), ("R", 0.1)]:
    e = make_flat_piece(f"Tadeo_Eye_{side}", circle_verts(sx, 1.35, 0.06, 16), mat_eye)
    e.location = Vector((0, -0.015, 0))

# Nose
n = make_flat_piece("Tadeo_Nose", circle_verts(0, 1.28, 0.035, 12), mat_nose)
n.location = Vector((0, -0.016, 0))

# Ears
for side, sx in [("L", -0.25), ("R", 0.25)]:
    make_flat_piece(f"Tadeo_Ear_{side}", [(sx - 0.06, 1.55), (sx + 0.06, 1.55), (sx, 1.72)], mat_body)

# Mouth (open O — surprise expression)
m = make_flat_piece("Tadeo_Mouth", circle_verts(0, 1.22, 0.04, 12), mat_eye)
m.location = Vector((0, -0.016, 0))

# Cheeks (white)
for side, sx in [("R", 0.15), ("L", -0.15)]:
    c = make_flat_piece(f"Tadeo_Cheek_{side}", circle_verts(sx, 1.25, 0.05, 12), mat_white, outline=False)
    c.location = Vector((0, -0.013, 0))

# ── TORSO ─────────────────────────────────────────────────────
make_flat_piece("Tadeo_Torso", [(-0.18, 1.0), (0.18, 1.0), (0.15, 0.55), (-0.15, 0.55)], mat_body)

# Belly patch (lighter — must READ against black body)
b = make_flat_piece("Tadeo_Belly", [(-0.08, 0.95), (0.08, 0.95), (0.06, 0.6), (-0.06, 0.6)], mat_belly, outline=False)
b.location = Vector((0, -0.012, 0))

# ══════════════════════════════════════════════════════════════
# ARMS — FIX #2: each arm = tube + glove, ALL on ONE shoulder bone
# No multi-bone chain → impossible to detach
# ══════════════════════════════════════════════════════════════

# Right arm tube (near camera, black)
make_flat_piece("Tadeo_ArmR", [
    (0.18, 1.0), (0.26, 1.0),
    (0.28, 0.58), (0.20, 0.58),
], mat_body)

# Right glove — WHITE, BIG (radius 0.10, was 0.08)
make_flat_piece("Tadeo_GloveR", circle_verts(0.24, 0.48, 0.10, 20), mat_white, outline=False)

# Left arm tube (far, grey) — no outline (grey covered by black shell)
make_flat_piece("Tadeo_ArmL", [
    (-0.26, 1.0), (-0.18, 1.0),
    (-0.20, 0.58), (-0.28, 0.58),
], mat_grey, outline=False)

# Left glove — WHITE, BIG
make_flat_piece("Tadeo_GloveL", circle_verts(-0.24, 0.48, 0.10, 20), mat_white, outline=False)

# ── LEGS (single piece per side, includes foot) ──────────────
# Right leg tube + foot (near, black) — all on ONE bone
make_flat_piece("Tadeo_LegR", [
    (0.02, 0.55), (0.14, 0.55), (0.13, 0.05), (0.03, 0.05),
], mat_body)
make_flat_piece("Tadeo_FootR", [
    (0.00, 0.05), (0.18, 0.05), (0.20, 0.0), (-0.02, 0.0),
], mat_body)

# Left leg tube + foot (far, grey) — all on ONE bone, no outline
make_flat_piece("Tadeo_LegL", [
    (-0.14, 0.55), (-0.02, 0.55), (-0.03, 0.05), (-0.13, 0.05),
], mat_grey, outline=False)
make_flat_piece("Tadeo_FootL", [
    (-0.18, 0.05), (0.00, 0.05), (0.02, 0.0), (-0.20, 0.0),
], mat_grey, outline=False)

# ── TAIL (thicker, more separated from leg) ───────────────────
TAIL_BASE_X = -0.20  # offset further from leg (was -0.12)
for i in range(6):
    seg_z_bot = 0.55 + i * 0.09
    seg_z_top = seg_z_bot + 0.09
    off_x = -0.06 * (i + 1) + 0.02 * (i * i / 5)
    seg_w = 0.09 - i * 0.004  # thicker (was 0.06)

    is_dark = (i % 2 == 0)
    seg = make_flat_piece(f"Tadeo_Tail_{i}", [
        (TAIL_BASE_X + off_x - seg_w, seg_z_bot),
        (TAIL_BASE_X + off_x + seg_w, seg_z_bot),
        (TAIL_BASE_X + off_x + seg_w - 0.005, seg_z_top),
        (TAIL_BASE_X + off_x - seg_w + 0.005, seg_z_top),
    ], mat_tail_dk if is_dark else mat_tail_lt, outline=is_dark)
    seg.location = Vector((0, -0.015, 0))  # in front of body, not behind

# ══════════════════════════════════════════════════════════════
# ARMATURE — simplified: single bone per arm, single bone per leg
# ══════════════════════════════════════════════════════════════
bpy.ops.object.armature_add(location=TADEO_ORIGIN)
armature_obj = bpy.context.active_object
armature_obj.name = "Tadeo_Rig"
armature = armature_obj.data
armature.name = "Tadeo_Armature"

bpy.ops.object.mode_set(mode='EDIT')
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

# Spine chain
add_bone("Root",  (0, 0, 0.55), (0, 0, 0.75))
add_bone("Spine", (0, 0, 0.75), (0, 0, 1.0), "Root")
add_bone("Neck",  (0, 0, 1.0),  (0, 0, 1.15), "Spine")
add_bone("Head",  (0, 0, 1.15), (0, 0, 1.5),  "Neck")

# Arms — ONE bone per arm, pivot at shoulder joint, straight down
add_bone("Shoulder_R", (0.18, 0, 1.0),  (0.18, 0, 0.40), "Spine")
add_bone("Shoulder_L", (-0.18, 0, 1.0), (-0.18, 0, 0.40), "Spine")

# Legs — ONE bone per leg, pivot at hip
add_bone("Leg_R", (0.08, 0, 0.55),  (0.08, 0, 0.0), "Root")
add_bone("Leg_L", (-0.08, 0, 0.55), (-0.08, 0, 0.0), "Root")

# Tail chain
prev = "Root"
for i in range(6):
    z_base = 0.55 + i * 0.09
    off_x = -0.06 * (i + 1) + 0.02 * (i * i / 5)
    add_bone(f"Tail_{i}",
             (TAIL_BASE_X + off_x, 0, z_base),
             (TAIL_BASE_X + off_x - 0.03, 0, z_base + 0.09),
             prev)
    prev = f"Tail_{i}"

bpy.ops.object.mode_set(mode='OBJECT')

# ── Parent mesh pieces to armature via vertex groups ──────────
piece_bone_map = {
    # Head
    "Tadeo_Head": "Head", "Tadeo_FaceMask": "Head",
    "Tadeo_Eye_L": "Head", "Tadeo_Eye_R": "Head",
    "Tadeo_Nose": "Head", "Tadeo_Ear_L": "Head", "Tadeo_Ear_R": "Head",
    "Tadeo_Mouth": "Head", "Tadeo_Cheek_R": "Head", "Tadeo_Cheek_L": "Head",
    # Torso
    "Tadeo_Torso": "Spine", "Tadeo_Belly": "Spine",
    # Arms — tube AND glove on SAME bone
    "Tadeo_ArmR": "Shoulder_R", "Tadeo_GloveR": "Shoulder_R",
    "Tadeo_ArmL": "Shoulder_L", "Tadeo_GloveL": "Shoulder_L",
    # Legs — tube AND foot on SAME bone
    "Tadeo_LegR": "Leg_R", "Tadeo_FootR": "Leg_R",
    "Tadeo_LegL": "Leg_L", "Tadeo_FootL": "Leg_L",
}
for i in range(6):
    piece_bone_map[f"Tadeo_Tail_{i}"] = f"Tail_{i}"

for piece_name, bone_name in piece_bone_map.items():
    obj = bpy.data.objects.get(piece_name)
    if not obj:
        print(f"[WARN] Missing: {piece_name}")
        continue
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')
    obj.parent = armature_obj
    mod = obj.modifiers.new("Armature", 'ARMATURE')
    mod.object = armature_obj

print(f"[TADEO S2] Built {len(piece_bone_map)} pieces, emission materials, single-bone arms/legs")

# ── FIX #3: Camera centered on Tadeo ─────────────────────────
cam = scene.camera
if cam.animation_data:
    cam.animation_data_clear()
# Center: Tadeo at TADEO_ORIGIN, mid-height Z~0.80
# Distance 1.3m along Y → 67% frame coverage (60-80% target)
cam.location = (1.2, -0.80, 0.80)
cam.rotation_euler = (math.radians(90), 0, 0)
cam.data.lens = 35

# Key light on Tadeo (casts shadow on wet floor)
bpy.ops.object.light_add(type='AREA', location=(0.0, -0.5, 2.5))
key = bpy.context.active_object
key.name = "TadeoKeyLight"
key.data.energy = 400
key.data.color = (1.0, 0.95, 0.85)
key.data.size = 1.5
key.rotation_euler = (math.radians(-50), math.radians(15), 0)

# ── Save ──────────────────────────────────────────────────────
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print(f"[TADEO S2] Saved: {BLEND_PATH}")
