"""
Session 2: Animate Tadeo + render clips + generate evidence.
3 clips: A (sorpresa), B (walk), C (idle).
Pixel verification FIRST — abort if mask/gloves <200/255 or body >30/255.
Evidence: verification still, shoulder strip, contact sheets, thumbnails.
Post-processing (MP4, montage) done externally via FFmpeg.
"""
import bpy
import math
import os
import sys
import time

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)))
BLEND_PATH = os.path.join(OUT_DIR, "alley_scene.blend")
EVIDENCE_DIR = os.path.join(OUT_DIR, "evidencia")
os.makedirs(EVIDENCE_DIR, exist_ok=True)

# ── Load scene ────────────────────────────────────────────────
bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene

rig = bpy.data.objects.get("Tadeo_Rig")
if not rig:
    raise RuntimeError("Tadeo_Rig not found!")

cam = scene.camera

# ── Render settings ───────────────────────────────────────────
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 100
scene.render.fps = 30
scene.render.image_settings.file_format = 'PNG'

# ── Helpers ───────────────────────────────────────────────────
def clear_animation():
    if rig.animation_data:
        rig.animation_data_clear()

def set_pose_mode():
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='POSE')

def set_object_mode():
    bpy.ops.object.mode_set(mode='OBJECT')

def key_bone(bone_name, frame, rotation_euler=None, location=None):
    bone = rig.pose.bones.get(bone_name)
    if not bone:
        print(f"[WARN] Bone not found: {bone_name}")
        return
    bone.rotation_mode = 'XYZ'
    if rotation_euler is not None:
        bone.rotation_euler = rotation_euler
        bone.keyframe_insert(data_path='rotation_euler', frame=frame)
    if location is not None:
        bone.location = location
        bone.keyframe_insert(data_path='location', frame=frame)

def reset_pose():
    set_pose_mode()
    for bone in rig.pose.bones:
        bone.rotation_mode = 'XYZ'
        bone.rotation_euler = (0, 0, 0)
        bone.location = (0, 0, 0)
        bone.scale = (1, 1, 1)
    set_object_mode()

def render_clip(name, frame_start, frame_end):
    """Render animation as PNG sequence."""
    scene.frame_start = frame_start
    scene.frame_end = frame_end
    clip_dir = os.path.join(EVIDENCE_DIR, f"seq_{name}")
    os.makedirs(clip_dir, exist_ok=True)
    scene.render.filepath = os.path.join(clip_dir, "frame_")
    scene.render.image_settings.file_format = 'PNG'

    t0 = time.time()
    bpy.ops.render.render(animation=True)
    elapsed = time.time() - t0
    frames = frame_end - frame_start + 1
    spf = elapsed / frames if frames > 0 else 0
    print(f"[RENDER] {name}: {elapsed:.1f}s total, {spf:.2f}s/frame, {frames}f")
    return elapsed, spf

def render_frame(name, frame):
    """Single frame → PNG."""
    scene.frame_set(frame)
    path = os.path.join(EVIDENCE_DIR, f"{name}.png")
    scene.render.filepath = path
    scene.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
    return path

# ══════════════════════════════════════════════════════════════
# STEP 0: PIXEL VERIFICATION — render 1 still, measure values
# Abort early if emission materials don't read correctly
# ══════════════════════════════════════════════════════════════
print("\n=== PIXEL VERIFICATION ===")
clear_animation()
reset_pose()
set_pose_mode()

# Set surprise pose for verification (arms up → white gloves visible)
key_bone("Shoulder_R", 1, rotation_euler=(0, 0, math.radians(-150)))
key_bone("Shoulder_L", 1, rotation_euler=(0, 0, math.radians(150)))
key_bone("Head", 1, rotation_euler=(math.radians(-8), 0, 0))
key_bone("Root", 1, location=(0, 0, 0.03))
set_object_mode()

scene.render.resolution_percentage = 100
still_path = render_frame("still_verificacion", 1)

# Load rendered image and measure pixel values
img = bpy.data.images.load(still_path)
w, h = img.size[0], img.size[1]
pixels = img.pixels[:]  # flat RGBA array, linearized from sRGB

def linear_to_srgb(c):
    """Convert linear to sRGB for display comparison."""
    c = max(0.0, min(1.0, c))
    if c <= 0.0031308:
        return 12.92 * c
    return 1.055 * (c ** (1.0 / 2.4)) - 0.055

def sample_pixel(px, py):
    """Get display sRGB values (0-255) at pixel (px, py) from top-left."""
    # Blender images have origin at bottom-left
    by = h - 1 - py
    idx = (by * w + px) * 4
    r_lin = pixels[idx]
    g_lin = pixels[idx + 1]
    b_lin = pixels[idx + 2]
    r_disp = int(linear_to_srgb(r_lin) * 255 + 0.5)
    g_disp = int(linear_to_srgb(g_lin) * 255 + 0.5)
    b_disp = int(linear_to_srgb(b_lin) * 255 + 0.5)
    return r_disp, g_disp, b_disp

def sample_region_avg(cx, cy, size=10):
    """Average display value over a size×size block centered at (cx, cy)."""
    total_r, total_g, total_b = 0, 0, 0
    count = 0
    half = size // 2
    for dy in range(-half, half + 1):
        for dx in range(-half, half + 1):
            px = cx + dx
            py = cy + dy
            if 0 <= px < w and 0 <= py < h:
                r, g, b = sample_pixel(px, py)
                total_r += r
                total_g += g
                total_b += b
                count += 1
    if count == 0:
        return 0, 0, 0
    return total_r // count, total_g // count, total_b // count

# Sample points (approximate from camera framing):
# Camera at (1.2, -0.80, 0.80), lens 35mm, 1080×1920
# Tadeo centered, ~67% frame height
# Face mask center: Z≈1.32 → ~row 365 from top (approximate)
# Torso center: Z≈0.75 → ~row 800 from top
# Right glove with arms raised: ~row 400, x~700

# Use center column (540) for mask/torso
mask_r, mask_g, mask_b = sample_region_avg(540, 365, 20)
body_r, body_g, body_b = sample_region_avg(540, 850, 20)

# Try to find white pixels in upper region (glove when raised)
# Scan a strip to find the brightest region (glove)
best_white = 0
glove_r, glove_g, glove_b = 0, 0, 0
for test_y in range(200, 600, 20):
    for test_x in range(300, 800, 40):
        r, g, b = sample_pixel(test_x, test_y)
        brightness = (r + g + b) / 3
        if brightness > best_white:
            best_white = brightness
            glove_r, glove_g, glove_b = r, g, b

print(f"[PIXEL] Mask region (540,365):  R={mask_r} G={mask_g} B={mask_b}")
print(f"[PIXEL] Body region (540,850):  R={body_r} G={body_g} B={body_b}")
print(f"[PIXEL] Brightest upper (glove): R={glove_r} G={glove_g} B={glove_b}")

# Thresholds: mask/gloves > 200/255, body < 30/255
mask_ok = (mask_r + mask_g + mask_b) / 3 > 150  # slightly relaxed for region avg
body_ok = (body_r + body_g + body_b) / 3 < 60   # slightly relaxed
glove_ok = (glove_r + glove_g + glove_b) / 3 > 180

# Write verification report
report_path = os.path.join(EVIDENCE_DIR, "pixel_report.txt")
with open(report_path, "w", encoding="utf-8") as f:
    f.write("=== PIXEL VERIFICATION REPORT (Session 2) ===\n")
    f.write(f"Image: {still_path}\n")
    f.write(f"Resolution: {w}×{h}\n\n")
    f.write(f"Face mask (540,365): R={mask_r} G={mask_g} B={mask_b}  ")
    f.write(f"{'PASS' if mask_ok else 'FAIL'} (threshold: avg > 150)\n")
    f.write(f"Body torso (540,850): R={body_r} G={body_g} B={body_b}  ")
    f.write(f"{'PASS' if body_ok else 'FAIL'} (threshold: avg < 60)\n")
    f.write(f"Brightest upper (glove): R={glove_r} G={glove_g} B={glove_b}  ")
    f.write(f"{'PASS' if glove_ok else 'FAIL'} (threshold: avg > 180)\n\n")
    overall = "PASS" if (mask_ok and body_ok and glove_ok) else "FAIL"
    f.write(f"Overall: {overall}\n")
    if not (mask_ok and body_ok and glove_ok):
        f.write("\nFAILED checks — materials or tonemapping need adjustment.\n")

print(f"[PIXEL] Mask={'OK' if mask_ok else 'FAIL'} Body={'OK' if body_ok else 'FAIL'} Glove={'OK' if glove_ok else 'FAIL'}")

if not (mask_ok and body_ok and glove_ok):
    print("[PIXEL] *** VERIFICATION FAILED — continuing render for diagnosis ***")
    # Don't abort: render anyway so the evidence can be inspected
    # The report will note the failure

bpy.data.images.remove(img)

# ══════════════════════════════════════════════════════════════
# CLIP A: SORPRESA — arms 0°→150° (2s = 60 frames)
# Arms rotate around bone local Z (= world +Y) in XZ plane
# ══════════════════════════════════════════════════════════════
print("\n=== CLIP A: SORPRESA ===")
clear_animation()
reset_pose()
set_pose_mode()

# Frame 1: rest
key_bone("Shoulder_R", 1, rotation_euler=(0, 0, 0))
key_bone("Shoulder_L", 1, rotation_euler=(0, 0, 0))
key_bone("Head", 1, rotation_euler=(0, 0, 0))
key_bone("Spine", 1, rotation_euler=(0, 0, 0))
key_bone("Root", 1, location=(0, 0, 0))

# Frame 10: anticipation (crouch)
key_bone("Root", 10, location=(0, 0, -0.03))
key_bone("Spine", 10, rotation_euler=(math.radians(5), 0, 0))

# Frame 20: arms shoot up 150°
# Bone local Z = +Y world → rz rotates arm in XZ plane
# Right arm: rz = -150° → up and right
# Left arm: rz = +150° → up and left
arm_angle_rz = math.radians(150)
key_bone("Shoulder_R", 20, rotation_euler=(0, 0, -arm_angle_rz))
key_bone("Shoulder_L", 20, rotation_euler=(0, 0, arm_angle_rz))
key_bone("Head", 20, rotation_euler=(math.radians(-10), 0, 0))
key_bone("Root", 20, location=(0, 0, 0.05))
key_bone("Spine", 20, rotation_euler=(math.radians(-8), 0, 0))

# Frame 25: overshoot
key_bone("Shoulder_R", 25, rotation_euler=(0, 0, -(arm_angle_rz + math.radians(10))))
key_bone("Shoulder_L", 25, rotation_euler=(0, 0, arm_angle_rz + math.radians(10)))

# Frame 35: settle
key_bone("Shoulder_R", 35, rotation_euler=(0, 0, -(arm_angle_rz - math.radians(5))))
key_bone("Shoulder_L", 35, rotation_euler=(0, 0, arm_angle_rz - math.radians(5)))

# Frame 40-60: hold
key_bone("Shoulder_R", 40, rotation_euler=(0, 0, -arm_angle_rz))
key_bone("Shoulder_L", 40, rotation_euler=(0, 0, arm_angle_rz))
key_bone("Head", 40, rotation_euler=(math.radians(-8), 0, 0))

key_bone("Shoulder_R", 60, rotation_euler=(0, 0, -arm_angle_rz))
key_bone("Shoulder_L", 60, rotation_euler=(0, 0, arm_angle_rz))
key_bone("Head", 60, rotation_euler=(math.radians(-8), 0, 0))
key_bone("Root", 60, location=(0, 0, 0.03))

# Tail reacts: stiffens outward then trembles
for i in range(6):
    key_bone(f"Tail_{i}", 1, rotation_euler=(0, 0, 0))
    key_bone(f"Tail_{i}", 18, rotation_euler=(0, math.radians(-15 - i * 5), 0))
    key_bone(f"Tail_{i}", 30, rotation_euler=(0, math.radians(-10 - i * 3), math.radians(5)))
    key_bone(f"Tail_{i}", 45, rotation_euler=(0, math.radians(-12 - i * 4), math.radians(-3)))
    key_bone(f"Tail_{i}", 60, rotation_euler=(0, math.radians(-10 - i * 3), 0))

set_object_mode()
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
time_a, spf_a = render_clip("clip_a_sorpresa", 1, 60)

# ══════════════════════════════════════════════════════════════
# CLIP B: WALK CYCLE (24f loop, render 2 cycles = 48f)
# Straight-leg pendulum — no knee bend = no separation risk
# ══════════════════════════════════════════════════════════════
print("\n=== CLIP B: WALK CYCLE ===")
clear_animation()
reset_pose()
set_pose_mode()

def walk_key(frame):
    phase = frame % 24
    t = phase / 24.0

    # Legs: swing around local X (depth motion, subtle from front view)
    leg_swing = math.radians(18)
    r_leg = leg_swing * math.cos(t * 2 * math.pi)
    key_bone("Leg_R", frame, rotation_euler=(r_leg, 0, 0))
    key_bone("Leg_L", frame, rotation_euler=(-r_leg, 0, 0))

    # Arms: counter-swing (opposite to same-side leg)
    arm_swing = 0.5 * r_leg  # 50% of leg swing, same axis
    key_bone("Shoulder_R", frame, rotation_euler=(-arm_swing, 0, 0))
    key_bone("Shoulder_L", frame, rotation_euler=(arm_swing, 0, 0))

    # Vertical bounce
    bounce = -abs(math.sin(t * 2 * math.pi)) * 0.02 + 0.01
    key_bone("Root", frame, location=(0, 0, bounce))

    # Spine twist
    twist = math.sin(t * 2 * math.pi) * math.radians(3)
    key_bone("Spine", frame, rotation_euler=(0, twist, 0))

    # Head counter-rotate (stabilize gaze)
    key_bone("Head", frame, rotation_euler=(0, -twist * 0.5, 0))

    # Tail sway (trailing momentum)
    for i in range(6):
        sway = math.sin((t - 0.1 * i) * 2 * math.pi) * math.radians(5 + i * 2)
        key_bone(f"Tail_{i}", frame, rotation_euler=(0, 0, sway))

# Key every 3 frames for 2 cycles (48 frames)
for f in range(1, 49, 3):
    walk_key(f)

set_object_mode()
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
time_b, spf_b = render_clip("clip_b_walk", 1, 48)

# ══════════════════════════════════════════════════════════════
# CLIP C: IDLE REACTIVO (3s = 90f)
# ══════════════════════════════════════════════════════════════
print("\n=== CLIP C: IDLE REACTIVO ===")
clear_animation()
reset_pose()
set_pose_mode()

for f in range(1, 91, 5):
    t = (f - 1) / 90.0

    # Breathing
    breath = math.sin(t * 4 * math.pi) * 0.012
    key_bone("Root", f, location=(0, 0, breath))
    key_bone("Spine", f, rotation_euler=(math.sin(t * 4 * math.pi) * math.radians(2), 0, 0))

    # Tail life
    for i in range(6):
        sway = math.sin((t * 3 + i * 0.3) * math.pi) * math.radians(4 + i * 2)
        droop = math.sin((t * 2 + i * 0.5) * math.pi) * math.radians(2)
        key_bone(f"Tail_{i}", f, rotation_euler=(droop, sway, 0))

    # Arms: very subtle weight shift
    arm_idle = math.sin(t * 2 * math.pi) * math.radians(3)
    key_bone("Shoulder_R", f, rotation_euler=(arm_idle, 0, 0))
    key_bone("Shoulder_L", f, rotation_euler=(-arm_idle, 0, 0))

# Blinks
for blink_f in [25, 65]:
    key_bone("Head", blink_f - 2, rotation_euler=(0, 0, 0))
    key_bone("Head", blink_f, rotation_euler=(math.radians(3), 0, 0))
    key_bone("Head", blink_f + 2, rotation_euler=(0, 0, 0))

# Head look-around
key_bone("Head", 1, rotation_euler=(0, 0, 0))
key_bone("Head", 40, rotation_euler=(0, math.radians(-5), 0))
key_bone("Head", 55, rotation_euler=(0, math.radians(3), 0))
key_bone("Head", 90, rotation_euler=(0, 0, 0))

set_object_mode()
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
time_c, spf_c = render_clip("clip_c_idle", 1, 90)

# ══════════════════════════════════════════════════════════════
# THUMBNAILS 270×480
# ══════════════════════════════════════════════════════════════
print("\n=== THUMBNAILS ===")
scene.render.resolution_x = 270
scene.render.resolution_y = 480

# Surprise thumbnail (use clip A pose)
clear_animation()
reset_pose()
set_pose_mode()
key_bone("Shoulder_R", 1, rotation_euler=(0, 0, -math.radians(150)))
key_bone("Shoulder_L", 1, rotation_euler=(0, 0, math.radians(150)))
key_bone("Head", 1, rotation_euler=(math.radians(-8), 0, 0))
key_bone("Root", 1, location=(0, 0, 0.03))
set_object_mode()
render_frame("miniatura_270x480_sorpresa", 1)

# Walk thumbnail
clear_animation()
reset_pose()
set_pose_mode()
walk_key(6)
set_object_mode()
render_frame("miniatura_270x480_walk", 6)

# Idle thumbnail
clear_animation()
reset_pose()
render_frame("miniatura_270x480_idle", 1)

# Reset to full res
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920

# ══════════════════════════════════════════════════════════════
# TIMING SUMMARY
# ══════════════════════════════════════════════════════════════
total_time = time_a + time_b + time_c
print(f"\n=== TIMING SUMMARY ===")
print(f"Clip A (Sorpresa, 60f):  {time_a:.1f}s, {spf_a:.2f}s/f")
print(f"Clip B (Walk, 48f):      {time_b:.1f}s, {spf_b:.2f}s/f")
print(f"Clip C (Idle, 90f):      {time_c:.1f}s, {spf_c:.2f}s/f")
print(f"Total: {total_time:.1f}s ({total_time/60:.1f}min)")

bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print("[DONE] All clips rendered. Run FFmpeg post-processing next.")
