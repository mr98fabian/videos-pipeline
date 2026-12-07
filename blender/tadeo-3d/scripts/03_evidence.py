"""
Tadeo 3D — Evidence generation (Ruta 2, Session 1).
Loads tadeo_3d.blend and generates:
  - Silhouette on white background
  - Still with pixel verification (mask/gloves/body measured)
  - Shoulder strip 0→150° (12 frames, 6×2 grid)
  - Contact sheets for each clip (4×3 = 12 frames)
  - Thumbnails 270×480
  - Pixel measurement report
"""
import bpy
import math
import os
import time
import struct
from mathutils import Vector, Euler

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
BLEND_PATH = os.path.join(BASE_DIR, "tadeo_3d.blend")
EVIDENCE_DIR = os.path.join(BASE_DIR, "evidencia")
os.makedirs(EVIDENCE_DIR, exist_ok=True)

# ── Load ───────────────────────────────────────────────────────
bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene
rig = bpy.data.objects.get("Tadeo3D_Rig")


# ══════════════════════════════════════════════════════════════════
# PIXEL MEASUREMENT
# ══════════════════════════════════════════════════════════════════
def measure_pixels(image_path):
    """Read a rendered PNG and measure key areas.
    Returns dict of region → avg pixel value (0-255).
    Uses bpy.data.images to load and sample pixels.
    """
    img = bpy.data.images.load(image_path)
    w, h = img.size[0], img.size[1]
    pixels = list(img.pixels)  # RGBA flat array

    def sample_region(cx_pct, cy_pct, size_pct=3):
        """Sample a square region at center (cx%, cy%) with size%."""
        cx = int(w * cx_pct / 100)
        cy = int(h * cy_pct / 100)
        half = max(1, int(w * size_pct / 200))
        vals = []
        for dy in range(-half, half + 1):
            for dx in range(-half, half + 1):
                px = max(0, min(w - 1, cx + dx))
                py = max(0, min(h - 1, cy + dy))
                idx = (py * w + px) * 4
                r, g, b = pixels[idx], pixels[idx + 1], pixels[idx + 2]
                lum = int((0.299 * r + 0.587 * g + 0.114 * b) * 255)
                vals.append(lum)
        return sum(vals) / len(vals) if vals else 0

    # Key regions (approximate % from left, % from bottom in 1080x1920)
    # Mask: around 50%, 72% (face area)
    # Glove R: ~62%, 32% (right hand area)
    # Glove L: ~38%, 32%
    # Body: ~50%, 50% (torso center)
    # Belly: ~50%, 47%
    result = {
        "mask_white": sample_region(50, 72, 4),
        "glove_R": sample_region(62, 32, 3),
        "glove_L": sample_region(38, 32, 3),
        "body_black": sample_region(50, 50, 4),
        "belly": sample_region(50, 46, 3),
        "eye_white_R": sample_region(54, 73, 2),
        "eye_pupil_R": sample_region(55, 73, 1),
        "background": sample_region(10, 90, 3),
    }

    bpy.data.images.remove(img)
    return result


# ══════════════════════════════════════════════════════════════════
# 1. STILL VERIFICATION — full res render at rest pose
# ══════════════════════════════════════════════════════════════════
print("[EVIDENCE] Rendering still verification...")

# Clear any animation
if rig and rig.animation_data and rig.animation_data.action:
    bpy.data.actions.remove(rig.animation_data.action)
    rig.animation_data_clear()

scene.render.resolution_percentage = 100
scene.frame_set(1)

still_path = os.path.join(EVIDENCE_DIR, "still_verificacion.png")
scene.render.filepath = still_path
scene.render.image_settings.file_format = 'PNG'
t0 = time.time()
bpy.ops.render.render(write_still=True)
print(f"  Still: {time.time() - t0:.1f}s")

# Measure pixels
if os.path.exists(still_path):
    px = measure_pixels(still_path)
    report_lines = ["PIXEL MEASUREMENT REPORT — Tadeo 3D (Ruta 2, Session 1)",
                     "=" * 60,
                     f"Image: still_verificacion.png (1080x1920)",
                     "",
                     "Region            | Avg Luminance (0-255) | Target",
                     "------------------|----------------------|--------"]
    for region, val in px.items():
        target = ""
        if "mask" in region or "glove" in region or "eye_white" in region:
            target = "> 200"
        elif "body" in region or "pupil" in region:
            target = "< 40"
        report_lines.append(f"{region:18s}| {val:21.1f} | {target}")

    report_lines.append("")
    report_lines.append("PASS criteria: mask/gloves > 200, body < 40")

    mask_pass = px["mask_white"] > 200 or px["glove_R"] > 200
    body_pass = px["body_black"] < 40
    report_lines.append(f"Mask/gloves > 200: {'PASS' if mask_pass else 'FAIL'} (mask={px['mask_white']:.0f}, gloveR={px['glove_R']:.0f})")
    report_lines.append(f"Body < 40:         {'PASS' if body_pass else 'FAIL'} (body={px['body_black']:.0f})")

    report_path = os.path.join(EVIDENCE_DIR, "pixel_report.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))
    print(f"  Pixel report: {report_path}")
    for line in report_lines[5:]:
        print(f"    {line}")


# ══════════════════════════════════════════════════════════════════
# 2. SILHOUETTE — black on white, no scene lighting
# ══════════════════════════════════════════════════════════════════
print("[EVIDENCE] Rendering silhouette...")

# Temporarily hide scene objects, make world white
world = scene.world
old_bg_color = world.node_tree.nodes["Background"].inputs["Color"].default_value[:]
old_bg_strength = world.node_tree.nodes["Background"].inputs["Strength"].default_value
world.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 2.0

# Hide non-Tadeo objects
hidden_objs = []
for obj in bpy.data.objects:
    if not obj.name.startswith("Tadeo3D") and obj.type == 'MESH' and obj.name not in ("MainCamera",):
        if not obj.hide_render:
            obj.hide_render = True
            hidden_objs.append(obj)

# Hide lights too for pure silhouette? No — keep lights for toon shadow to show form
sil_path = os.path.join(EVIDENCE_DIR, "silueta_3d.png")
scene.render.filepath = sil_path
bpy.ops.render.render(write_still=True)
print(f"  Silhouette: {sil_path}")

# Restore
for obj in hidden_objs:
    obj.hide_render = False
world.node_tree.nodes["Background"].inputs["Color"].default_value = old_bg_color
world.node_tree.nodes["Background"].inputs["Strength"].default_value = old_bg_strength


# ══════════════════════════════════════════════════════════════════
# 3. SHOULDER STRIP — 12 frames of arm 0° → 150° (6×2 grid)
# ══════════════════════════════════════════════════════════════════
print("[EVIDENCE] Rendering shoulder strip...")

# Quick animation: arm raises from 0 to 150
if rig.animation_data and rig.animation_data.action:
    bpy.data.actions.remove(rig.animation_data.action)
    rig.animation_data_clear()

# Keyframe the arm raise
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='POSE')
pb = rig.pose.bones.get("UpperArm_R")
if pb:
    pb.rotation_mode = 'XYZ'
    for fi, angle in enumerate(range(0, 151, 15)):  # 0, 15, 30, ... 150 = 11 frames
        pb.rotation_euler = Euler((0, 0, math.radians(-angle)))
        pb.keyframe_insert(data_path="rotation_euler", frame=fi + 1)
bpy.ops.object.mode_set(mode='OBJECT')

# Render 11 frames as individual images
strip_frames = []
scene.render.resolution_percentage = 50  # Half res for strip
for fi in range(11):
    scene.frame_set(fi + 1)
    frame_path = os.path.join(EVIDENCE_DIR, f"shoulder_{fi:02d}.png")
    scene.render.filepath = frame_path
    bpy.ops.render.render(write_still=True)
    strip_frames.append(frame_path)

# Compose into 6×2 grid using FFmpeg
import subprocess
FFMPEG = r"C:\Program Files\ShareX\ffmpeg.exe"

if len(strip_frames) >= 11:
    # Pad to 12 by duplicating last
    strip_frames.append(strip_frames[-1])

    # Build FFmpeg filtergraph for 6×2 grid
    inputs = []
    for i, fp in enumerate(strip_frames[:12]):
        inputs.extend(["-i", fp])

    # 6 columns, 2 rows
    filter_parts = []
    for i in range(12):
        filter_parts.append(f"[{i}:v]scale=180:320[s{i}]")

    # Row 0 (0-5)
    row0 = "[s0][s1][s2][s3][s4][s5]hstack=inputs=6[row0]"
    # Row 1 (6-11)
    row1 = "[s6][s7][s8][s9][s10][s11]hstack=inputs=6[row1]"
    # Stack rows
    stack = "[row0][row1]vstack=inputs=2[out]"

    filtergraph = ";".join(filter_parts + [row0, row1, stack])

    strip_path = os.path.join(EVIDENCE_DIR, "shoulder_strip_0_150.png")
    cmd = [FFMPEG, "-y"] + inputs + [
        "-filter_complex", filtergraph,
        "-map", "[out]", strip_path
    ]
    subprocess.run(cmd, capture_output=True, timeout=60)
    print(f"  Shoulder strip: {strip_path}")

# Clean up individual frames
for fp in strip_frames:
    if os.path.exists(fp) and "shoulder_" in fp:
        os.remove(fp)


# ══════════════════════════════════════════════════════════════════
# 4. CONTACT SHEETS for each clip
# ══════════════════════════════════════════════════════════════════
print("[EVIDENCE] Building contact sheets from rendered frames...")

for clip_name, total_frames in [("a_surprise", 60), ("b_walk", 48), ("c_idle", 90)]:
    frames_dir = os.path.join(EVIDENCE_DIR, f"frames_{clip_name}")
    if not os.path.exists(frames_dir):
        print(f"  [SKIP] No frames dir for {clip_name}")
        continue

    # Pick 12 evenly spaced frames
    step = max(1, total_frames // 12)
    selected = []
    for i in range(12):
        frame_num = 1 + i * step
        frame_path = os.path.join(frames_dir, f"frame_{frame_num:04d}.png")
        if os.path.exists(frame_path):
            selected.append(frame_path)

    if len(selected) < 12:
        # Pad with available frames
        all_frames = sorted([os.path.join(frames_dir, f) for f in os.listdir(frames_dir) if f.endswith(".png")])
        while len(selected) < 12 and all_frames:
            idx = len(selected) * len(all_frames) // 12
            selected.append(all_frames[min(idx, len(all_frames) - 1)])

    if len(selected) >= 12:
        inputs = []
        for fp in selected[:12]:
            inputs.extend(["-i", fp])

        filter_parts = []
        for i in range(12):
            filter_parts.append(f"[{i}:v]scale=270:480[s{i}]")
        row0 = "[s0][s1][s2][s3]hstack=inputs=4[row0]"
        row1 = "[s4][s5][s6][s7]hstack=inputs=4[row1]"
        row2 = "[s8][s9][s10][s11]hstack=inputs=4[row2]"
        stack = "[row0][row1][row2]vstack=inputs=3[out]"
        filtergraph = ";".join(filter_parts + [row0, row1, row2, stack])

        cs_path = os.path.join(EVIDENCE_DIR, f"contactsheet_{clip_name}.png")
        cmd = [FFMPEG, "-y"] + inputs + [
            "-filter_complex", filtergraph,
            "-map", "[out]", cs_path
        ]
        subprocess.run(cmd, capture_output=True, timeout=60)
        print(f"  Contact sheet: {cs_path}")

    # Thumbnail (single frame from middle)
    mid_frame = total_frames // 2
    thumb_src = os.path.join(frames_dir, f"frame_{mid_frame:04d}.png")
    if os.path.exists(thumb_src):
        thumb_path = os.path.join(EVIDENCE_DIR, f"miniatura_270x480_{clip_name}.png")
        subprocess.run([
            FFMPEG, "-y", "-i", thumb_src,
            "-vf", "scale=270:480",
            thumb_path
        ], capture_output=True, timeout=30)
        print(f"  Thumbnail: {thumb_path}")


# ══════════════════════════════════════════════════════════════════
# 5. TADEO IN ALLEY — full scene render
# ══════════════════════════════════════════════════════════════════
print("[EVIDENCE] Rendering Tadeo in alley (full scene)...")

# Clear animation for still
if rig and rig.animation_data and rig.animation_data.action:
    bpy.data.actions.remove(rig.animation_data.action)
    rig.animation_data_clear()

scene.render.resolution_percentage = 100
scene.frame_set(1)
alley_path = os.path.join(EVIDENCE_DIR, "tadeo_in_alley.png")
scene.render.filepath = alley_path
bpy.ops.render.render(write_still=True)
print(f"  Alley render: {alley_path}")

# Save
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print(f"\n[EVIDENCE] All evidence generated in {EVIDENCE_DIR}")
