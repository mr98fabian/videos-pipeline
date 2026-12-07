"""Quick verify: render 1 frame at 50% res to check Tadeo is visible + pixel values."""
import bpy
import math
import os

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)))
BLEND_PATH = os.path.join(OUT_DIR, "alley_scene.blend")
EVIDENCE_DIR = os.path.join(OUT_DIR, "evidencia")
os.makedirs(EVIDENCE_DIR, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene

rig = bpy.data.objects.get("Tadeo_Rig")
if not rig:
    raise RuntimeError("Tadeo_Rig not found!")

# List Tadeo objects for debug
tadeo_objs = [o for o in bpy.data.objects if o.name.startswith("Tadeo_")]
for o in tadeo_objs:
    wl = o.matrix_world.translation
    print(f"  {o.name:30s} world=({wl.x:.2f}, {wl.y:.2f}, {wl.z:.2f})")

# Set surprise pose
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='POSE')
for bone in rig.pose.bones:
    bone.rotation_mode = 'XYZ'
    bone.rotation_euler = (0, 0, 0)
    bone.location = (0, 0, 0)

sr = rig.pose.bones.get("Shoulder_R")
sl = rig.pose.bones.get("Shoulder_L")
if sr:
    sr.rotation_euler = (0, 0, math.radians(-150))
if sl:
    sl.rotation_euler = (0, 0, math.radians(150))

bpy.ops.object.mode_set(mode='OBJECT')

# Render at 50%
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 50
scene.render.image_settings.file_format = 'PNG'
scene.frame_set(1)

out = os.path.join(EVIDENCE_DIR, "quick_verify.png")
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
print(f"[VERIFY] Rendered: {out}")
