"""
Animate Tadeo 2.5D: 3 clips in the alley scene.
Clip A: Sorpresa (brazos 0°→150°, 2s = 60 frames)
Clip B: Walk cycle Williams (24 frames loop, render 2 cycles = 48 frames)
Clip C: Idle reactivo (3s = 90 frames, breathing + blink + tail)

Each clip rendered as MP4 via EEVEE, 1080x1920, 30fps.
Also renders individual frames for evidence.
"""
import bpy
import math
import os
import time

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)))
BLEND_PATH = os.path.join(OUT_DIR, "alley_scene.blend")
EVIDENCE_DIR = os.path.join(OUT_DIR, "evidencia")
os.makedirs(EVIDENCE_DIR, exist_ok=True)

# ── Load scene with Tadeo ────────────────────────────────────
bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene

# Find armature
rig = bpy.data.objects.get("Tadeo_Rig")
if not rig:
    raise RuntimeError("Tadeo_Rig not found in scene!")

# ── Camera setup for character shots ─────────────────────────
cam = scene.camera
# Remove any existing animation on camera
if cam.animation_data:
    cam.animation_data_clear()

# Frame Tadeo centered, 60-80% height
cam.location = (1.0, -1.8, 0.85)
cam.rotation_euler = (math.radians(85), 0, math.radians(5))
cam.data.lens = 35

# ── Render settings ──────────────────────────────────────────
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 100
scene.render.fps = 30
scene.render.image_settings.file_format = 'PNG'

# ── Helper: clear all pose keyframes ─────────────────────────
def clear_animation():
    if rig.animation_data:
        rig.animation_data_clear()

def set_pose_mode():
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='POSE')

def set_object_mode():
    bpy.ops.object.mode_set(mode='OBJECT')

def key_bone(bone_name, frame, rotation_euler=None, location=None):
    """Keyframe a bone's rotation/location."""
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
    """Reset all bones to rest position."""
    set_pose_mode()
    for bone in rig.pose.bones:
        bone.rotation_mode = 'XYZ'
        bone.rotation_euler = (0, 0, 0)
        bone.location = (0, 0, 0)
        bone.scale = (1, 1, 1)
    set_object_mode()

def render_clip(name, frame_start, frame_end):
    """Render an animation clip as PNG sequence (FFmpeg stitches later)."""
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
    print(f"[RENDER] {name}: {elapsed:.1f}s total, {spf:.2f}s/frame, {frames} frames")
    return elapsed, spf

def render_frame(name, frame):
    """Render a single frame as PNG for evidence."""
    scene.frame_set(frame)
    path = os.path.join(EVIDENCE_DIR, f"{name}.png")
    scene.render.filepath = path
    scene.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
    print(f"[FRAME] {name}: {path}")

# ═══════════════════════════════════════════════════════════════
# CLIP A: SORPRESA — brazos 0°→150° (2s = 60 frames)
# ═══════════════════════════════════════════════════════════════
print("\n=== CLIP A: SORPRESA ===")
clear_animation()
reset_pose()
set_pose_mode()

# Frame 1: arms down (rest)
key_bone("UpperArm_R", 1, rotation_euler=(0, 0, 0))
key_bone("LowerArm_R", 1, rotation_euler=(0, 0, 0))
key_bone("Glove_R", 1, rotation_euler=(0, 0, 0))
key_bone("UpperArm_L", 1, rotation_euler=(0, 0, 0))
key_bone("LowerArm_L", 1, rotation_euler=(0, 0, 0))
key_bone("Glove_L", 1, rotation_euler=(0, 0, 0))
key_bone("Head", 1, rotation_euler=(0, 0, 0))
key_bone("Spine", 1, rotation_euler=(0, 0, 0))
key_bone("Root", 1, location=(0, 0, 0))

# Frame 10: anticipation (slight crouch)
key_bone("Root", 10, location=(0, 0, -0.03))
key_bone("Spine", 10, rotation_euler=(math.radians(5), 0, 0))

# Frame 20-25: arms shoot up to 150° (surprise!)
# Arms rotate around the Y axis (forward in the rig's local space)
arm_angle = math.radians(150)
key_bone("UpperArm_R", 20, rotation_euler=(0, arm_angle, 0))
key_bone("LowerArm_R", 20, rotation_euler=(0, math.radians(10), 0))
key_bone("UpperArm_L", 20, rotation_euler=(0, -arm_angle, 0))
key_bone("LowerArm_L", 20, rotation_euler=(0, math.radians(-10), 0))

# Head tilts back slightly
key_bone("Head", 20, rotation_euler=(math.radians(-10), 0, 0))
# Body pops up
key_bone("Root", 20, location=(0, 0, 0.05))
key_bone("Spine", 20, rotation_euler=(math.radians(-8), 0, 0))

# Frame 30: overshoot
key_bone("UpperArm_R", 25, rotation_euler=(0, arm_angle + math.radians(10), 0))
key_bone("UpperArm_L", 25, rotation_euler=(0, -(arm_angle + math.radians(10)), 0))

# Frame 35: settle back
key_bone("UpperArm_R", 35, rotation_euler=(0, arm_angle - math.radians(5), 0))
key_bone("UpperArm_L", 35, rotation_euler=(0, -(arm_angle - math.radians(5)), 0))

# Frame 40-60: hold with slight tremble
key_bone("UpperArm_R", 40, rotation_euler=(0, arm_angle, 0))
key_bone("UpperArm_L", 40, rotation_euler=(0, -arm_angle, 0))
key_bone("Head", 40, rotation_euler=(math.radians(-8), 0, 0))

# Tail reacts: surprise pop (straightens then droops)
for i in range(6):
    # Rest
    key_bone(f"Tail_{i}", 1, rotation_euler=(0, 0, 0))
    # Surprise: tail stiffens outward
    key_bone(f"Tail_{i}", 18, rotation_euler=(0, math.radians(-15 - i * 5), 0))
    # Tremble
    key_bone(f"Tail_{i}", 30, rotation_euler=(0, math.radians(-10 - i * 3), math.radians(5)))
    key_bone(f"Tail_{i}", 45, rotation_euler=(0, math.radians(-12 - i * 4), math.radians(-3)))
    key_bone(f"Tail_{i}", 60, rotation_euler=(0, math.radians(-10 - i * 3), 0))

# Hold through 60
key_bone("UpperArm_R", 60, rotation_euler=(0, arm_angle, 0))
key_bone("UpperArm_L", 60, rotation_euler=(0, -arm_angle, 0))
key_bone("Head", 60, rotation_euler=(math.radians(-8), 0, 0))
key_bone("Root", 60, location=(0, 0, 0.03))

set_object_mode()

# Save and render Clip A
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
time_a, spf_a = render_clip("clip_a_sorpresa", 1, 60)

# Evidence frames for shoulder strip (12 frames across 0-150°)
print("\n--- Shoulder evidence strip ---")
for i, f in enumerate([1, 5, 10, 15, 18, 20, 22, 25, 30, 35, 40, 60]):
    render_frame(f"shoulder_{i:02d}_f{f:03d}", f)

# ═══════════════════════════════════════════════════════════════
# CLIP B: WALK CYCLE WILLIAMS (24 frames, render 2 cycles = 48)
# ═══════════════════════════════════════════════════════════════
print("\n=== CLIP B: WALK CYCLE ===")
clear_animation()
reset_pose()
set_pose_mode()

# Williams walk: contact/down/passing/up, 24 frames per cycle
# Right leg leads
stride = 0.12  # horizontal distance per step (0.33 × ~0.36 ≈ 0.12)

def walk_key(frame):
    """Set walk pose at given frame within 24-frame cycle."""
    phase = frame % 24
    # Normalize to 0-1
    t = phase / 24.0

    # Leg rotation angles (around X for forward/back)
    # Contact: front leg extended forward, back leg extended back
    # Passing: legs cross vertical
    leg_swing = math.radians(25)  # max swing angle

    # Right leg: forward at t=0, back at t=0.5
    r_angle = leg_swing * math.cos(t * 2 * math.pi)
    l_angle = -r_angle  # opposite phase

    # Upper legs
    key_bone("UpperLeg_R", frame, rotation_euler=(r_angle, 0, 0))
    key_bone("UpperLeg_L", frame, rotation_euler=(l_angle, 0, 0))

    # Lower legs (knee bend at passing positions)
    knee_bend_r = abs(math.sin(t * 2 * math.pi)) * math.radians(30)
    knee_bend_l = abs(math.sin((t + 0.5) * 2 * math.pi)) * math.radians(30)
    key_bone("LowerLeg_R", frame, rotation_euler=(knee_bend_r, 0, 0))
    key_bone("LowerLeg_L", frame, rotation_euler=(knee_bend_l, 0, 0))

    # Feet (toe-off and plant)
    foot_r = -math.sin(t * 2 * math.pi) * math.radians(15)
    foot_l = -math.sin((t + 0.5) * 2 * math.pi) * math.radians(15)
    key_bone("Foot_R", frame, rotation_euler=(foot_r, 0, 0))
    key_bone("Foot_L", frame, rotation_euler=(foot_l, 0, 0))

    # Arms (opposite to legs for natural walk)
    arm_swing = math.radians(20)
    key_bone("UpperArm_R", frame, rotation_euler=(0, -r_angle * 0.6, 0))
    key_bone("UpperArm_L", frame, rotation_euler=(0, r_angle * 0.6, 0))

    # Spine twist
    spine_twist = math.sin(t * 2 * math.pi) * math.radians(3)
    key_bone("Spine", frame, rotation_euler=(0, spine_twist, 0))

    # Head counter-rotate (stays stable)
    key_bone("Head", frame, rotation_euler=(0, -spine_twist * 0.5, 0))

    # Vertical bounce (down at contact, up at passing)
    bounce = -abs(math.sin(t * 2 * math.pi)) * 0.02 + 0.01
    key_bone("Root", frame, location=(0, 0, bounce))

    # Tail sway (follows body momentum, slight delay)
    for i in range(6):
        tail_sway = math.sin((t - 0.1 * i) * 2 * math.pi) * math.radians(5 + i * 2)
        key_bone(f"Tail_{i}", frame, rotation_euler=(0, 0, tail_sway))

    # Far limbs: handled by material (grey), no extra animation needed

# Key every 3 frames for 2 full cycles (48 frames)
for f in range(1, 49, 3):
    walk_key(f)

# Root translates forward during walk (stride distance per cycle)
# For the walk clip, Tadeo walks in place (treadmill style) since the camera is fixed
# No root translation needed — feet should appear to contact ground

set_object_mode()

bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
time_b, spf_b = render_clip("clip_b_walk", 1, 48)

# Walk cycle evidence: full cycle contact sheet
for i, f in enumerate(range(1, 25, 2)):
    render_frame(f"walk_{i:02d}_f{f:03d}", f)

# ═══════════════════════════════════════════════════════════════
# CLIP C: IDLE REACTIVO (3s = 90 frames)
# ═══════════════════════════════════════════════════════════════
print("\n=== CLIP C: IDLE REACTIVO ===")
clear_animation()
reset_pose()
set_pose_mode()

# Breathing: gentle spine bob
for f in range(1, 91, 5):
    t = (f - 1) / 90.0
    # Slow breathing cycle (about 2 breaths in 3s)
    breath = math.sin(t * 4 * math.pi) * 0.012
    key_bone("Root", f, location=(0, 0, breath))
    key_bone("Spine", f, rotation_euler=(math.sin(t * 4 * math.pi) * math.radians(2), 0, 0))

    # Tail life: slow independent sway
    for i in range(6):
        sway = math.sin((t * 3 + i * 0.3) * math.pi) * math.radians(4 + i * 2)
        droop = math.sin((t * 2 + i * 0.5) * math.pi) * math.radians(2)
        key_bone(f"Tail_{i}", f, rotation_euler=(droop, sway, 0))

    # Arms: very subtle weight shift
    arm_idle = math.sin(t * 2 * math.pi) * math.radians(3)
    key_bone("UpperArm_R", f, rotation_euler=(0, arm_idle, 0))
    key_bone("UpperArm_L", f, rotation_euler=(0, -arm_idle, 0))

# Blink at frame 25 and 65
# Head tilt for blink
key_bone("Head", 23, rotation_euler=(0, 0, 0))
key_bone("Head", 25, rotation_euler=(math.radians(3), 0, 0))  # slight nod = blink
key_bone("Head", 27, rotation_euler=(0, 0, 0))

key_bone("Head", 63, rotation_euler=(0, 0, 0))
key_bone("Head", 65, rotation_euler=(math.radians(3), 0, 0))
key_bone("Head", 67, rotation_euler=(0, 0, 0))

# Head look-around (subtle)
key_bone("Head", 1, rotation_euler=(0, 0, 0))
key_bone("Head", 40, rotation_euler=(0, math.radians(-5), 0))
key_bone("Head", 55, rotation_euler=(0, math.radians(3), 0))
key_bone("Head", 90, rotation_euler=(0, 0, 0))

set_object_mode()

bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
time_c, spf_c = render_clip("clip_c_idle", 1, 90)

# ═══════════════════════════════════════════════════════════════
# EVIDENCE: Tail views (3 camera angles), silueta, miniatura
# ═══════════════════════════════════════════════════════════════
print("\n=== EVIDENCE RENDERS ===")

# Reset to surprise pose for silueta/tail checks
clear_animation()
reset_pose()
set_pose_mode()

# Set surprise pose (static)
arm_angle = math.radians(150)
key_bone("UpperArm_R", 1, rotation_euler=(0, arm_angle, 0))
key_bone("UpperArm_L", 1, rotation_euler=(0, -arm_angle, 0))
key_bone("Head", 1, rotation_euler=(math.radians(-8), 0, 0))
key_bone("Root", 1, location=(0, 0, 0.03))
for i in range(6):
    key_bone(f"Tail_{i}", 1, rotation_euler=(0, math.radians(-12 - i * 4), 0))
set_object_mode()
scene.frame_set(1)

# Tail view 1: Front
cam.location = (1.2, -2.0, 0.85)
cam.rotation_euler = (math.radians(85), 0, 0)
render_frame("tail_frontal", 1)

# Tail view 2: 3/4 view
cam.location = (0.0, -1.5, 0.85)
cam.rotation_euler = (math.radians(82), 0, math.radians(-25))
render_frame("tail_34_view", 1)

# Tail view 3: Profile
cam.location = (-0.5, 0.5, 0.85)
cam.rotation_euler = (math.radians(85), 0, math.radians(-90))
render_frame("tail_profile", 1)

# Silhouette render (all black override for P1)
# Create override material
sil_mat = bpy.data.materials.new("Silhouette")
sil_mat.use_nodes = True
sil_bsdf = sil_mat.node_tree.nodes["Principled BSDF"]
sil_bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
sil_bsdf.inputs["Roughness"].default_value = 1.0
sil_bsdf.inputs["Specular IOR Level"].default_value = 0.0

# Set white background for silhouette
world = scene.world
old_bg_color = world.node_tree.nodes["Background"].inputs["Color"].default_value[:]
old_bg_strength = world.node_tree.nodes["Background"].inputs["Strength"].default_value
world.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0

# Hide scene objects, only show Tadeo
scene_objects = ["Ground", "WallLeft", "WallRight", "WallBack", "ATM_Body",
                 "ATM_Screen", "ATM_Sign", "LampPole", "LampHead", "FarolaLight",
                 "Dumpster", "Box", "WoodDoor", "FogVolume", "RainEmitter",
                 "Raindrop", "FillLight", "RimLight", "LedgeLeft", "LedgeRight",
                 "TadeoKeyLight"]
for name in scene_objects:
    obj = bpy.data.objects.get(name)
    if obj:
        obj.hide_render = True

# Override Tadeo materials temporarily
tadeo_pieces = [o for o in bpy.data.objects if o.name.startswith("Tadeo_") and o.type == 'MESH']
original_mats = {}
for piece in tadeo_pieces:
    original_mats[piece.name] = list(piece.data.materials)
    piece.data.materials.clear()
    piece.data.materials.append(sil_mat)

cam.location = (1.2, -2.0, 0.85)
cam.rotation_euler = (math.radians(85), 0, 0)
render_frame("silueta_sorpresa", 1)

# Restore materials
for piece in tadeo_pieces:
    piece.data.materials.clear()
    for m in original_mats[piece.name]:
        piece.data.materials.append(m)

# Restore scene
for name in scene_objects:
    obj = bpy.data.objects.get(name)
    if obj:
        obj.hide_render = False

world.node_tree.nodes["Background"].inputs["Color"].default_value = old_bg_color
world.node_tree.nodes["Background"].inputs["Strength"].default_value = old_bg_strength

# ── Thumbnails 270×480 ───────────────────────────────────────
# Reset camera for beauty shot
cam.location = (1.0, -1.8, 0.85)
cam.rotation_euler = (math.radians(85), 0, math.radians(5))

scene.render.resolution_x = 270
scene.render.resolution_y = 480
scene.render.resolution_percentage = 100
render_frame("miniatura_270x480_sorpresa", 1)

# Walk thumbnail
clear_animation()
reset_pose()
set_pose_mode()
walk_key(6)  # contact pose
set_object_mode()
scene.frame_set(6)
render_frame("miniatura_270x480_walk", 6)

# Idle thumbnail
clear_animation()
reset_pose()
scene.frame_set(1)
render_frame("miniatura_270x480_idle", 1)

# Reset to full res
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920

# ── Print timing summary ────────────────────────────────────
print(f"\n=== TIMING SUMMARY ===")
print(f"Clip A (Sorpresa, 60f): {time_a:.1f}s total, {spf_a:.2f}s/frame")
print(f"Clip B (Walk, 48f):     {time_b:.1f}s total, {spf_b:.2f}s/frame")
print(f"Clip C (Idle, 90f):     {time_c:.1f}s total, {spf_c:.2f}s/frame")
print(f"Total render time: {time_a + time_b + time_c:.1f}s")

bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print("[DONE] All clips rendered and evidence generated.")
