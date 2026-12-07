"""
Tadeo 3D — Animation clips + rendering (Ruta 2, Session 1).
Loads tadeo_3d.blend, creates 3 clips:
  A — Surprise: arms 0° → 150° with head tilt
  B — Walk Williams: 2 cycles, feet planted, stride
  C — Idle reactive: subtle breathing + tail sway
Renders each clip + contact sheets.
"""
import bpy
import math
import os
import time
from mathutils import Vector, Euler

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
BLEND_PATH = os.path.join(BASE_DIR, "tadeo_3d.blend")
EVIDENCE_DIR = os.path.join(BASE_DIR, "evidencia")
os.makedirs(EVIDENCE_DIR, exist_ok=True)

# ── Load ───────────────────────────────────────────────────────
bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene
rig = bpy.data.objects.get("Tadeo3D_Rig")
if not rig:
    raise RuntimeError("Tadeo3D_Rig not found in blend file")

RENDER_PCT = 100  # Full res for final clips


# ══════════════════════════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════════════════════════
def clear_animation():
    """Remove all keyframes from rig."""
    if rig.animation_data and rig.animation_data.action:
        bpy.data.actions.remove(rig.animation_data.action)
    rig.animation_data_clear()


def set_bone_key(bone_name, frame, rotation_euler=None, location=None):
    """Keyframe a pose bone at the given frame."""
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='POSE')
    pb = rig.pose.bones.get(bone_name)
    if not pb:
        print(f"  [WARN] Bone not found: {bone_name}")
        return
    pb.rotation_mode = 'XYZ'
    if rotation_euler is not None:
        pb.rotation_euler = Euler(tuple(math.radians(a) for a in rotation_euler))
        pb.keyframe_insert(data_path="rotation_euler", frame=frame)
    if location is not None:
        pb.location = Vector(location)
        pb.keyframe_insert(data_path="location", frame=frame)
    bpy.ops.object.mode_set(mode='OBJECT')


def set_ease_all():
    """Set all keyframes to BEZIER + EASE_IN_OUT."""
    if not rig.animation_data or not rig.animation_data.action:
        return
    action = rig.animation_data.action
    fcs = []
    if hasattr(action, 'fcurves'):
        fcs = action.fcurves
    else:
        for layer in action.layers:
            for strip in layer.strips:
                # Blender 5.3: channelbag (not channels)
                bags = getattr(strip, 'channelbags', None) or getattr(strip, 'channelbag', None)
                if bags is None:
                    continue
                # bags may be a single object or iterable
                if not hasattr(bags, '__iter__'):
                    bags = [bags]
                for bag in bags:
                    fcs.extend(bag.fcurves)
    for fc in fcs:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.easing = 'EASE_IN_OUT'


def render_clip(name, frame_start, frame_end, fps=30):
    """Render an image sequence, then compile to mp4."""
    scene.frame_start = frame_start
    scene.frame_end = frame_end
    scene.render.fps = fps
    scene.render.resolution_percentage = RENDER_PCT

    # Render frames as PNG
    frames_dir = os.path.join(EVIDENCE_DIR, f"frames_{name}")
    os.makedirs(frames_dir, exist_ok=True)
    scene.render.filepath = os.path.join(frames_dir, "frame_")
    scene.render.image_settings.file_format = 'PNG'

    t0 = time.time()
    bpy.ops.render.render(animation=True)
    render_time = time.time() - t0

    n_frames = frame_end - frame_start + 1
    print(f"[RENDER] {name}: {n_frames} frames in {render_time:.1f}s ({render_time/n_frames:.2f}s/frame)")

    # FFmpeg assemble to mp4
    mp4_path = os.path.join(EVIDENCE_DIR, f"clip_{name}.mp4")
    import subprocess
    ffmpeg_cmd = [
        r"C:\Program Files\ShareX\ffmpeg.exe", "-y",
        "-framerate", str(fps),
        "-i", os.path.join(frames_dir, "frame_%04d.png"),
        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
        "-vf", "scale=1080:1920",
        mp4_path
    ]
    subprocess.run(ffmpeg_cmd, capture_output=True, timeout=120)
    if os.path.exists(mp4_path):
        print(f"[RENDER] Clip: {mp4_path}")
    else:
        print(f"[WARN] FFmpeg failed for {name}")

    return render_time, n_frames


# ══════════════════════════════════════════════════════════════════
# CLIP A — SURPRISE (arms 0° → 150°, head tilt, eyes wide)
# 60 frames = 2s at 30fps
# ══════════════════════════════════════════════════════════════════
print("\n[CLIP A] Surprise — arms 0→150°")
clear_animation()

# Frame 1: rest pose (arms down)
for bone in ["UpperArm_R", "UpperArm_L", "ForeArm_R", "ForeArm_L",
             "Head", "Spine", "Chest", "Root"]:
    set_bone_key(bone, 1, rotation_euler=(0, 0, 0))

# Tail rest
for i in range(6):
    set_bone_key(f"Tail_{i}", 1, rotation_euler=(0, 0, 0))

# Frame 10: start raising arms
set_bone_key("UpperArm_R", 10, rotation_euler=(0, 0, 0))
set_bone_key("UpperArm_L", 10, rotation_euler=(0, 0, 0))

# Frame 30: arms at 90° (surprise peak)
set_bone_key("UpperArm_R", 30, rotation_euler=(0, 0, -120))  # Raise right up
set_bone_key("UpperArm_L", 30, rotation_euler=(0, 0, 120))   # Raise left up
set_bone_key("ForeArm_R", 30, rotation_euler=(0, 0, -30))    # Slight forearm bend
set_bone_key("ForeArm_L", 30, rotation_euler=(0, 0, 30))
set_bone_key("Head", 30, rotation_euler=(0, 0, -8))           # Head tilt
set_bone_key("Chest", 30, rotation_euler=(-5, 0, 0))          # Lean back

# Frame 45: arms at 150° (maximum)
set_bone_key("UpperArm_R", 45, rotation_euler=(0, 0, -150))
set_bone_key("UpperArm_L", 45, rotation_euler=(0, 0, 150))
set_bone_key("ForeArm_R", 45, rotation_euler=(0, 0, -20))
set_bone_key("ForeArm_L", 45, rotation_euler=(0, 0, 20))
set_bone_key("Head", 45, rotation_euler=(5, 0, -10))
set_bone_key("Chest", 45, rotation_euler=(-8, 0, 0))

# Tail startled — curl up
for i in range(6):
    set_bone_key(f"Tail_{i}", 30, rotation_euler=(15 + i * 3, 0, 5))
    set_bone_key(f"Tail_{i}", 45, rotation_euler=(20 + i * 4, 0, 8))

# Frame 60: settle slightly (anticipation hold)
set_bone_key("UpperArm_R", 60, rotation_euler=(0, 0, -140))
set_bone_key("UpperArm_L", 60, rotation_euler=(0, 0, 140))
set_bone_key("Head", 60, rotation_euler=(3, 0, -5))
set_bone_key("Chest", 60, rotation_euler=(-5, 0, 0))

set_ease_all()
a_time, a_frames = render_clip("a_surprise", 1, 60)


# ══════════════════════════════════════════════════════════════════
# CLIP B — WALK WILLIAMS (2 cycles = 48 frames at 30fps)
# Classic flour-sack walk: contact → down → passing → up → contact
# ══════════════════════════════════════════════════════════════════
print("\n[CLIP B] Walk Williams — 2 cycles")
clear_animation()

CYCLE = 24  # 24 frames per full step cycle
TOTAL_WALK = CYCLE * 2  # 2 full cycles

# Walk keyframes — per-frame breakdown for one cycle:
# Frame 0: Contact R forward, L back
# Frame 6: Down (squash)
# Frame 12: Passing (one leg up)
# Frame 18: Up (stretch)
# Frame 24: Contact L forward, R back (mirror of frame 0)

for cycle in range(2):
    base = cycle * CYCLE + 1  # 1-based

    # -- Contact: R forward, L back --
    f = base
    set_bone_key("Root", f, rotation_euler=(0, 0, 0), location=(0, 0, 0))
    set_bone_key("Hip_R", f, rotation_euler=(30, 0, 0))     # R forward
    set_bone_key("Knee_R", f, rotation_euler=(-5, 0, 0))    # Mostly straight
    set_bone_key("Ankle_R", f, rotation_euler=(-25, 0, 0))  # Heel contact
    set_bone_key("Hip_L", f, rotation_euler=(-25, 0, 0))    # L back
    set_bone_key("Knee_L", f, rotation_euler=(-10, 0, 0))
    set_bone_key("Ankle_L", f, rotation_euler=(15, 0, 0))   # Toe push
    set_bone_key("Chest", f, rotation_euler=(3, 0, -3))
    set_bone_key("UpperArm_R", f, rotation_euler=(0, 0, 15))   # Opposing arm
    set_bone_key("UpperArm_L", f, rotation_euler=(0, 0, -20))
    set_bone_key("Head", f, rotation_euler=(0, 0, 2))
    for ti in range(6):
        set_bone_key(f"Tail_{ti}", f, rotation_euler=(0, -5 - ti, 3))

    # -- Down (squash) --
    f = base + 6
    set_bone_key("Root", f, location=(0, 0, -0.02))  # Dip
    set_bone_key("Hip_R", f, rotation_euler=(20, 0, 0))
    set_bone_key("Knee_R", f, rotation_euler=(-25, 0, 0))  # Bent
    set_bone_key("Ankle_R", f, rotation_euler=(-10, 0, 0))
    set_bone_key("Hip_L", f, rotation_euler=(-15, 0, 0))
    set_bone_key("Knee_L", f, rotation_euler=(-5, 0, 0))
    set_bone_key("Ankle_L", f, rotation_euler=(20, 0, 0))
    set_bone_key("Chest", f, rotation_euler=(5, 0, 0))
    set_bone_key("UpperArm_R", f, rotation_euler=(0, 0, 5))
    set_bone_key("UpperArm_L", f, rotation_euler=(0, 0, -10))

    # -- Passing (R planted, L swinging through) --
    f = base + 12
    set_bone_key("Root", f, location=(0, 0, 0))
    set_bone_key("Hip_R", f, rotation_euler=(5, 0, 0))     # Vertical
    set_bone_key("Knee_R", f, rotation_euler=(-15, 0, 0))
    set_bone_key("Ankle_R", f, rotation_euler=(0, 0, 0))
    set_bone_key("Hip_L", f, rotation_euler=(5, 0, 0))     # Swinging forward
    set_bone_key("Knee_L", f, rotation_euler=(-45, 0, 0))  # Lifted knee
    set_bone_key("Ankle_L", f, rotation_euler=(10, 0, 0))
    set_bone_key("Chest", f, rotation_euler=(0, 0, 3))
    set_bone_key("UpperArm_R", f, rotation_euler=(0, 0, -10))
    set_bone_key("UpperArm_L", f, rotation_euler=(0, 0, 10))
    set_bone_key("Head", f, rotation_euler=(0, 0, -2))
    for ti in range(6):
        set_bone_key(f"Tail_{ti}", f, rotation_euler=(0, 5 + ti, -3))

    # -- Up (stretch, L forward) --
    f = base + 18
    set_bone_key("Root", f, location=(0, 0, 0.02))  # Rise
    set_bone_key("Hip_R", f, rotation_euler=(-10, 0, 0))   # R going back
    set_bone_key("Knee_R", f, rotation_euler=(-5, 0, 0))
    set_bone_key("Ankle_R", f, rotation_euler=(10, 0, 0))
    set_bone_key("Hip_L", f, rotation_euler=(20, 0, 0))    # L swinging forward
    set_bone_key("Knee_L", f, rotation_euler=(-20, 0, 0))
    set_bone_key("Ankle_L", f, rotation_euler=(-15, 0, 0))
    set_bone_key("Chest", f, rotation_euler=(-2, 0, 0))
    set_bone_key("UpperArm_R", f, rotation_euler=(0, 0, -20))
    set_bone_key("UpperArm_L", f, rotation_euler=(0, 0, 15))

# End pose = mirror of start (loop-ready)
f = TOTAL_WALK + 1
set_bone_key("Root", f, rotation_euler=(0, 0, 0), location=(0, 0, 0))
set_bone_key("Hip_R", f, rotation_euler=(30, 0, 0))
set_bone_key("Knee_R", f, rotation_euler=(-5, 0, 0))
set_bone_key("Hip_L", f, rotation_euler=(-25, 0, 0))
set_bone_key("Knee_L", f, rotation_euler=(-10, 0, 0))
set_bone_key("Chest", f, rotation_euler=(3, 0, -3))
set_bone_key("Head", f, rotation_euler=(0, 0, 2))

set_ease_all()
b_time, b_frames = render_clip("b_walk", 1, TOTAL_WALK)


# ══════════════════════════════════════════════════════════════════
# CLIP C — IDLE REACTIVE (breathing + tail sway + subtle head bob)
# 90 frames = 3s at 30fps
# ══════════════════════════════════════════════════════════════════
print("\n[CLIP C] Idle reactive")
clear_animation()

IDLE_FRAMES = 90

# Breathing cycle: Chest scale up/down, Root slight bob
for f in range(1, IDLE_FRAMES + 1, 15):
    phase = (f - 1) / 30.0  # ~2s cycle
    breathe = 0.015 * math.sin(phase * math.pi * 2)
    set_bone_key("Root", f, location=(0, 0, breathe))
    set_bone_key("Chest", f, rotation_euler=(breathe * 100, 0, 0))

# Head subtle bob
for f in range(1, IDLE_FRAMES + 1, 10):
    phase = (f - 1) / 45.0
    tilt = 3 * math.sin(phase * math.pi * 2)
    nod = 2 * math.cos(phase * math.pi * 1.5)
    set_bone_key("Head", f, rotation_euler=(nod, 0, tilt))

# Tail sway — sinusoidal wave
for f in range(1, IDLE_FRAMES + 1, 6):
    phase = (f - 1) / 30.0
    for ti in range(6):
        delay = ti * 0.3
        sway = 8 * math.sin((phase - delay) * math.pi * 2)
        curl = 3 * math.cos((phase - delay) * math.pi * 1.5)
        set_bone_key(f"Tail_{ti}", f, rotation_euler=(curl, sway, 0))

# Arms gentle swing
for f in range(1, IDLE_FRAMES + 1, 15):
    phase = (f - 1) / 45.0
    swing = 5 * math.sin(phase * math.pi * 2)
    set_bone_key("UpperArm_R", f, rotation_euler=(0, 0, swing))
    set_bone_key("UpperArm_L", f, rotation_euler=(0, 0, -swing))

set_ease_all()
c_time, c_frames = render_clip("c_idle", 1, IDLE_FRAMES)


# ══════════════════════════════════════════════════════════════════
# MONTAGE — concatenate the 3 clips
# ══════════════════════════════════════════════════════════════════
import subprocess

clips = [
    os.path.join(EVIDENCE_DIR, "clip_a_surprise.mp4"),
    os.path.join(EVIDENCE_DIR, "clip_b_walk.mp4"),
    os.path.join(EVIDENCE_DIR, "clip_c_idle.mp4"),
]
existing = [c for c in clips if os.path.exists(c)]

if len(existing) == 3:
    concat_list = os.path.join(EVIDENCE_DIR, "concat.txt")
    with open(concat_list, "w") as f:
        for c in existing:
            f.write(f"file '{c}'\n")

    montage_path = os.path.join(EVIDENCE_DIR, "montaje_3d.mp4")
    subprocess.run([
        r"C:\Program Files\ShareX\ffmpeg.exe", "-y", "-f", "concat", "-safe", "0",
        "-i", concat_list,
        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
        montage_path
    ], capture_output=True, timeout=120)
    print(f"[MONTAGE] {montage_path}")

# ══════════════════════════════════════════════════════════════════
# TIMING REPORT
# ══════════════════════════════════════════════════════════════════
total_time = a_time + b_time + c_time
total_frames = a_frames + b_frames + c_frames
print(f"\n[TIMING] Total: {total_frames} frames in {total_time:.1f}s ({total_time/total_frames:.2f}s/frame)")
print(f"  A: {a_frames}f / {a_time:.1f}s / {a_time/a_frames:.2f} s/f")
print(f"  B: {b_frames}f / {b_time:.1f}s / {b_time/b_frames:.2f} s/f")
print(f"  C: {c_frames}f / {c_time:.1f}s / {c_time/c_frames:.2f} s/f")
print(f"  Factory estimate 60s Short (1800f): {total_time/total_frames * 1800 / 60:.1f} min")

# Save blend with animations
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print(f"[3D] Saved with animations: {BLEND_PATH}")
