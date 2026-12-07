"""Diagnose emission: hide fog, boost white to 10, try Standard color management."""
import bpy
import math
import os

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)))
BLEND_PATH = os.path.join(OUT_DIR, "alley_scene.blend")
EVIDENCE_DIR = os.path.join(OUT_DIR, "evidencia")

bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene
rig = bpy.data.objects.get("Tadeo_Rig")

# Set surprise pose
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='POSE')
for bone in rig.pose.bones:
    bone.rotation_mode = 'XYZ'
    bone.rotation_euler = (0, 0, 0)
    bone.location = (0, 0, 0)
sr = rig.pose.bones.get("Shoulder_R")
sl = rig.pose.bones.get("Shoulder_L")
if sr: sr.rotation_euler = (0, 0, math.radians(-150))
if sl: sl.rotation_euler = (0, 0, math.radians(150))
bpy.ops.object.mode_set(mode='OBJECT')

scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 50
scene.render.image_settings.file_format = 'PNG'
scene.frame_set(1)

# ── Inspect materials ──
print("\n=== MATERIAL INSPECTION ===")
for obj in bpy.data.objects:
    if obj.name.startswith("Tadeo_") and obj.type == 'MESH':
        mats = [slot.material.name if slot.material else "NONE" for slot in obj.material_slots]
        print(f"  {obj.name:30s} materials={mats}")
        # Check first material's node tree
        if obj.material_slots and obj.material_slots[0].material:
            mat = obj.material_slots[0].material
            if mat.node_tree:
                for node in mat.node_tree.nodes:
                    if node.type == 'EMISSION':
                        col = node.inputs["Color"].default_value[:]
                        st = node.inputs["Strength"].default_value
                        print(f"    → Emission: color={col[:3]}, strength={st}")

# ── TEST 1: Normal render (with fog) ──
out1 = os.path.join(EVIDENCE_DIR, "diag_normal.png")
scene.render.filepath = out1
bpy.ops.render.render(write_still=True)
print(f"\n[DIAG] Test 1 (normal): {out1}")

# ── TEST 2: Hide fog ──
fog = bpy.data.objects.get("FogVolume")
if fog:
    fog.hide_render = True
    print("[DIAG] Fog hidden")

out2 = os.path.join(EVIDENCE_DIR, "diag_nofog.png")
scene.render.filepath = out2
bpy.ops.render.render(write_still=True)
print(f"[DIAG] Test 2 (no fog): {out2}")

# ── TEST 3: No fog + Standard color management ──
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'

out3 = os.path.join(EVIDENCE_DIR, "diag_nofog_standard.png")
scene.render.filepath = out3
bpy.ops.render.render(write_still=True)
print(f"[DIAG] Test 3 (no fog + Standard): {out3}")

# Restore
if fog:
    fog.hide_render = False
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
