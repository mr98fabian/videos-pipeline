"""Test: render with outline offset=-1 (behind) vs no outline on white pieces."""
import bpy
import math
import os

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)))
BLEND_PATH = os.path.join(OUT_DIR, "alley_scene.blend")
EVIDENCE_DIR = os.path.join(OUT_DIR, "evidencia")

bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene

# Set surprise pose
rig = bpy.data.objects.get("Tadeo_Rig")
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

# ── TEST 1: Flip outline offset to -1 on ALL Tadeo pieces ──
print("\n=== TEST 1: outline offset = -1 (behind) ===")
for obj in bpy.data.objects:
    if obj.name.startswith("Tadeo_") and obj.type == 'MESH':
        for mod in obj.modifiers:
            if mod.name == "Outline" and mod.type == 'SOLIDIFY':
                mod.offset = -1.0
                print(f"  {obj.name}: Outline offset → -1.0")

out1 = os.path.join(EVIDENCE_DIR, "test_outline_behind.png")
scene.render.filepath = out1
bpy.ops.render.render(write_still=True)
print(f"[TEST] Outline behind: {out1}")

# ── TEST 2: Remove outline entirely from white pieces ──
print("\n=== TEST 2: no outline on white pieces ===")
white_pieces = ["Tadeo_FaceMask", "Tadeo_GloveR", "Tadeo_GloveL",
                "Tadeo_Cheek_R", "Tadeo_Cheek_L", "Tadeo_Belly"]
for name in white_pieces:
    obj = bpy.data.objects.get(name)
    if obj:
        for mod in list(obj.modifiers):
            if mod.name == "Outline":
                obj.modifiers.remove(mod)
                print(f"  {name}: Outline removed")

out2 = os.path.join(EVIDENCE_DIR, "test_no_outline_white.png")
scene.render.filepath = out2
bpy.ops.render.render(write_still=True)
print(f"[TEST] No outline on whites: {out2}")

# ── Pixel check on test 2 ──
img = bpy.data.images.load(out2)
w, h = img.size
pixels = list(img.pixels)

def sample_rgb(px, py):
    idx = (py * w + px) * 4
    r, g, b = pixels[idx], pixels[idx+1], pixels[idx+2]
    # linear to sRGB
    def l2s(v):
        return int((v ** (1/2.2)) * 255) if v > 0 else 0
    return l2s(r), l2s(g), l2s(b)

# Sample at 50% resolution: 540x960
# Face mask center ~ (270, 670) at 50%
# Glove R ~ (350, 300) at 50%
# Body center ~ (270, 500) at 50%
samples = {
    "FaceMask_center": (270, 670),
    "GloveR": (350, 300),
    "GloveL": (190, 300),
    "Body_center": (270, 500),
    "Background": (100, 500),
}
print("\n=== PIXEL VALUES (sRGB 0-255) ===")
for label, (px, py) in samples.items():
    r, g, b = sample_rgb(px, py)
    print(f"  {label:20s} @ ({px},{py}): R={r} G={g} B={b}")
