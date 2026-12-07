"""
Build the KoreX alley scene: B/W alley with ATM, streetlamp, rain, fog.
Procedural materials, EEVEE, 1080x1920 vertical.
Reference: misiones/referencia-25d-todo-blender.webp
"""
import bpy
import math
import os

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)))
BLEND_PATH = os.path.join(OUT_DIR, "alley_scene.blend")

# ── Clean slate ──────────────────────────────────────────────
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 100
scene.render.fps = 30
scene.frame_start = 1
scene.frame_end = 180  # 6s at 30fps

# EEVEE settings for volumetrics and reflections
eevee = scene.eevee
eevee.use_volumetric_shadows = True
# SSR/refraction managed via ray tracing in EEVEE Next (Blender 5.3)
try:
    eevee.use_ssr = True
    eevee.use_ssr_refraction = True
except AttributeError:
    pass  # Blender 5.3 uses ray tracing instead of legacy SSR

# World: dark ambient
world = bpy.data.worlds.new("AlleyWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.01, 0.01, 0.01, 1)
bg.inputs["Strength"].default_value = 0.3

# ── Helper functions ─────────────────────────────────────────
def make_grey_mat(name, value, roughness=0.8, metallic=0.0):
    """Create a flat grey material."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (value, value, value, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat

def make_brick_mat(name, base_val=0.25):
    """Procedural brick material in greyscale."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes["Principled BSDF"]

    # Brick texture
    tex_coord = nodes.new('ShaderNodeTexCoord')
    mapping = nodes.new('ShaderNodeMapping')
    mapping.inputs["Scale"].default_value = (4.0, 8.0, 1.0)
    links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    brick = nodes.new('ShaderNodeTexBrick')
    brick.inputs["Color1"].default_value = (base_val, base_val, base_val, 1)
    brick.inputs["Color2"].default_value = (base_val * 0.7, base_val * 0.7, base_val * 0.7, 1)
    brick.inputs["Mortar"].default_value = (base_val * 0.4, base_val * 0.4, base_val * 0.4, 1)
    brick.inputs["Scale"].default_value = 6.0
    brick.inputs["Mortar Size"].default_value = 0.015
    links.new(mapping.outputs["Vector"], brick.inputs["Vector"])
    links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])

    # Bump from brick factor
    bump = nodes.new('ShaderNodeBump')
    bump.inputs["Strength"].default_value = 0.3
    links.new(brick.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Roughness"].default_value = 0.85
    return mat

def make_wet_ground_mat(name):
    """Wet cobblestone/concrete with reflections."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes["Principled BSDF"]

    tex_coord = nodes.new('ShaderNodeTexCoord')
    mapping = nodes.new('ShaderNodeMapping')
    mapping.inputs["Scale"].default_value = (3.0, 3.0, 3.0)
    links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    # Noise for variation
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs["Scale"].default_value = 15.0
    noise.inputs["Detail"].default_value = 6.0
    links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    # Voronoi for cobblestone pattern
    voronoi = nodes.new('ShaderNodeTexVoronoi')
    voronoi.inputs["Scale"].default_value = 8.0
    links.new(mapping.outputs["Vector"], voronoi.inputs["Vector"])

    # Mix colors
    mix = nodes.new('ShaderNodeMixRGB')
    mix.inputs["Color1"].default_value = (0.12, 0.12, 0.12, 1)
    mix.inputs["Color2"].default_value = (0.18, 0.18, 0.18, 1)
    links.new(noise.outputs["Fac"], mix.inputs["Fac"])
    links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])

    # Wet = low roughness for reflections
    bsdf.inputs["Roughness"].default_value = 0.15
    bsdf.inputs["Specular IOR Level"].default_value = 0.8

    # Bump
    bump = nodes.new('ShaderNodeBump')
    bump.inputs["Strength"].default_value = 0.2
    links.new(voronoi.outputs["Distance"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat

def make_metal_mat(name, value=0.4):
    """Metallic material for ATM, dumpsters."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (value, value, value, 1)
    bsdf.inputs["Metallic"].default_value = 0.9
    bsdf.inputs["Roughness"].default_value = 0.3
    return mat

# ── GROUND ───────────────────────────────────────────────────
bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
ground = bpy.context.active_object
ground.name = "Ground"
ground.data.materials.append(make_wet_ground_mat("WetGround"))

# ── WALLS ────────────────────────────────────────────────────
# Left wall
bpy.ops.mesh.primitive_cube_add(size=1, location=(-2.5, 1, 3))
wall_l = bpy.context.active_object
wall_l.name = "WallLeft"
wall_l.scale = (0.15, 10, 3)
wall_l.data.materials.append(make_brick_mat("BrickLeft", 0.22))

# Right wall
bpy.ops.mesh.primitive_cube_add(size=1, location=(2.5, 1, 3))
wall_r = bpy.context.active_object
wall_r.name = "WallRight"
wall_r.scale = (0.15, 10, 3)
wall_r.data.materials.append(make_brick_mat("BrickRight", 0.28))

# Back wall (closing the alley)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 8, 3))
wall_b = bpy.context.active_object
wall_b.name = "WallBack"
wall_b.scale = (2.65, 0.15, 3)
wall_b.data.materials.append(make_brick_mat("BrickBack", 0.20))

# Left wall ledge / cornice
bpy.ops.mesh.primitive_cube_add(size=1, location=(-2.3, 1, 5.8))
ledge_l = bpy.context.active_object
ledge_l.name = "LedgeLeft"
ledge_l.scale = (0.25, 10, 0.1)
ledge_l.data.materials.append(make_grey_mat("LedgeMat", 0.18, 0.9))

# Right wall ledge
bpy.ops.mesh.primitive_cube_add(size=1, location=(2.3, 1, 5.8))
ledge_r = bpy.context.active_object
ledge_r.name = "LedgeRight"
ledge_r.scale = (0.25, 10, 0.1)
ledge_r.data.materials.append(make_grey_mat("LedgeMatR", 0.18, 0.9))

# ── ATM (hero object) ───────────────────────────────────────
# Main body
bpy.ops.mesh.primitive_cube_add(size=1, location=(2.0, 1.5, 1.2))
atm_body = bpy.context.active_object
atm_body.name = "ATM_Body"
atm_body.scale = (0.4, 0.3, 0.8)
atm_body.data.materials.append(make_metal_mat("ATM_Metal", 0.35))

# Screen
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.59, 1.5, 1.5))
atm_screen = bpy.context.active_object
atm_screen.name = "ATM_Screen"
atm_screen.scale = (0.001, 0.2, 0.15)
atm_screen.rotation_euler = (0, math.radians(90), 0)
# Emissive screen material
screen_mat = bpy.data.materials.new("ATM_Screen_Mat")
screen_mat.use_nodes = True
nodes = screen_mat.node_tree.nodes
links = screen_mat.node_tree.links
bsdf = nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.15, 0.15, 0.15, 1)
bsdf.inputs["Emission Color"].default_value = (0.4, 0.45, 0.5, 1)
bsdf.inputs["Emission Strength"].default_value = 15.0
atm_screen.data.materials.append(screen_mat)

# ATM "ATM" text sign (simple plane above)
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.59, 1.5, 1.85))
atm_sign = bpy.context.active_object
atm_sign.name = "ATM_Sign"
atm_sign.scale = (0.001, 0.15, 0.05)
atm_sign.rotation_euler = (0, math.radians(90), 0)
sign_mat = bpy.data.materials.new("ATM_Sign_Mat")
sign_mat.use_nodes = True
sign_bsdf = sign_mat.node_tree.nodes["Principled BSDF"]
sign_bsdf.inputs["Base Color"].default_value = (0.6, 0.6, 0.6, 1)
sign_bsdf.inputs["Emission Color"].default_value = (0.5, 0.5, 0.5, 1)
sign_bsdf.inputs["Emission Strength"].default_value = 2.0
atm_sign.data.materials.append(sign_mat)

# ── STREETLAMP ───────────────────────────────────────────────
# Pole
bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=4, location=(-1.8, -1, 2))
pole = bpy.context.active_object
pole.name = "LampPole"
pole.data.materials.append(make_metal_mat("LampMetal", 0.2))

# Lamp head
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.15, location=(-1.8, -1, 4.1))
lamp_head = bpy.context.active_object
lamp_head.name = "LampHead"
lamp_mat = bpy.data.materials.new("LampGlass")
lamp_mat.use_nodes = True
lamp_bsdf = lamp_mat.node_tree.nodes["Principled BSDF"]
lamp_bsdf.inputs["Base Color"].default_value = (0.9, 0.85, 0.7, 1)
lamp_bsdf.inputs["Emission Color"].default_value = (1.0, 0.9, 0.7, 1)
lamp_bsdf.inputs["Emission Strength"].default_value = 15.0
lamp_bsdf.inputs["Alpha"].default_value = 0.8
lamp_mat.blend_method = 'BLEND' if hasattr(lamp_mat, 'blend_method') else None
lamp_head.data.materials.append(lamp_mat)

# Actual light inside lamp
bpy.ops.object.light_add(type='POINT', location=(-1.8, -1, 4.1))
lamp_light = bpy.context.active_object
lamp_light.name = "FarolaLight"
lamp_light.data.energy = 3000
lamp_light.data.color = (1.0, 0.9, 0.7)
lamp_light.data.shadow_soft_size = 0.5
lamp_light.data.use_shadow = True

# Fill light from ATM side (cool, dimmer)
bpy.ops.object.light_add(type='AREA', location=(1.5, 1.5, 2.5))
fill = bpy.context.active_object
fill.name = "FillLight"
fill.data.energy = 200
fill.data.color = (0.7, 0.8, 1.0)
fill.data.size = 2.0
fill.rotation_euler = (math.radians(-45), 0, math.radians(-30))

# Rim light from behind
bpy.ops.object.light_add(type='SPOT', location=(0, 5, 4))
rim = bpy.context.active_object
rim.name = "RimLight"
rim.data.energy = 1500
rim.data.color = (0.9, 0.9, 1.0)
rim.data.spot_size = math.radians(60)
rim.rotation_euler = (math.radians(-60), 0, 0)

# ── DUMPSTER / CONTAINERS ───────────────────────────────────
bpy.ops.mesh.primitive_cube_add(size=1, location=(-1.5, 3, 0.5))
dump = bpy.context.active_object
dump.name = "Dumpster"
dump.scale = (0.5, 0.4, 0.5)
dump.data.materials.append(make_metal_mat("DumpMetal", 0.15))

# Small box
bpy.ops.mesh.primitive_cube_add(size=1, location=(-1.8, 2, 0.25))
box = bpy.context.active_object
box.name = "Box"
box.scale = (0.25, 0.25, 0.25)
box.data.materials.append(make_grey_mat("BoxMat", 0.3, 0.9))

# ── WOODEN DOOR (must read as wood) ─────────────────────────
bpy.ops.mesh.primitive_cube_add(size=1, location=(2.34, -1.5, 1.2))
door = bpy.context.active_object
door.name = "WoodDoor"
door.scale = (0.05, 0.5, 1.2)

wood_mat = bpy.data.materials.new("Wood")
wood_mat.use_nodes = True
nodes = wood_mat.node_tree.nodes
links = wood_mat.node_tree.links
bsdf = nodes["Principled BSDF"]

# Wood grain with wave texture
tex_coord = nodes.new('ShaderNodeTexCoord')
mapping = nodes.new('ShaderNodeMapping')
mapping.inputs["Scale"].default_value = (1.0, 1.0, 5.0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

wave = nodes.new('ShaderNodeTexWave')
wave.wave_type = 'BANDS'
wave.bands_direction = 'Z'
wave.inputs["Scale"].default_value = 3.0
wave.inputs["Distortion"].default_value = 4.0
wave.inputs["Detail"].default_value = 3.0
wave.inputs["Detail Scale"].default_value = 2.0
links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

noise = nodes.new('ShaderNodeTexNoise')
noise.inputs["Scale"].default_value = 20.0
noise.inputs["Detail"].default_value = 4.0
links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

mix = nodes.new('ShaderNodeMixRGB')
mix.blend_type = 'MULTIPLY'
mix.inputs["Fac"].default_value = 0.3
mix.inputs["Color1"].default_value = (0.3, 0.3, 0.3, 1)  # grey wood base
links.new(wave.outputs["Color"], mix.inputs["Color1"])
links.new(noise.outputs["Fac"], mix.inputs["Color2"])

# Color ramp for wood tones in grey
ramp = nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color = (0.15, 0.15, 0.15, 1)
ramp.color_ramp.elements[1].color = (0.35, 0.35, 0.35, 1)
links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

bsdf.inputs["Roughness"].default_value = 0.75

bump = nodes.new('ShaderNodeBump')
bump.inputs["Strength"].default_value = 0.15
links.new(wave.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

door.data.materials.append(wood_mat)

# ── FOG VOLUME ───────────────────────────────────────────────
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 1, 2.5))
fog = bpy.context.active_object
fog.name = "FogVolume"
fog.scale = (5, 10, 5)
fog.display_type = 'WIRE'

fog_mat = bpy.data.materials.new("FogMat")
fog_mat.use_nodes = True
nodes = fog_mat.node_tree.nodes
links = fog_mat.node_tree.links

# Remove principled, use volume
for n in nodes:
    nodes.remove(n)

output = nodes.new('ShaderNodeOutputMaterial')
vol_scatter = nodes.new('ShaderNodeVolumePrincipled')
vol_scatter.inputs["Density"].default_value = 0.008
vol_scatter.inputs["Anisotropy"].default_value = 0.3
links.new(vol_scatter.outputs["Volume"], output.inputs["Volume"])

fog.data.materials.append(fog_mat)

# ── CAMERA ───────────────────────────────────────────────────
bpy.ops.object.camera_add(location=(0.3, -5, 2.0))
cam = bpy.context.active_object
cam.name = "MainCamera"
cam.rotation_euler = (math.radians(78), 0, math.radians(2))
cam.data.lens = 28
scene.camera = cam

# Camera push-in animation (6s)
cam.location = (0.3, -5, 2.0)
cam.keyframe_insert(data_path="location", frame=1)
cam.location = (0.2, -1.0, 1.5)
cam.keyframe_insert(data_path="location", frame=180)

# Smooth easing
try:
    action = cam.animation_data.action
    # Blender 5.x: fcurves may be in action.layers[0].strips[0].channels
    if hasattr(action, 'fcurves'):
        fcs = action.fcurves
    else:
        fcs = []
        for layer in action.layers:
            for strip in layer.strips:
                for ch in strip.channels:
                    fcs.extend(ch.fcurves)
    for fc in fcs:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.easing = 'EASE_IN_OUT'
except Exception as e:
    print(f"[WARN] Could not set easing: {e}")

# ── RAIN (particle system) ──────────────────────────────────
# Rain emitter plane above scene
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 1, 6))
rain_emitter = bpy.context.active_object
rain_emitter.name = "RainEmitter"
rain_emitter.hide_render = True

# Particle system
ps_mod = rain_emitter.modifiers.new("Rain", 'PARTICLE_SYSTEM')
ps = rain_emitter.particle_systems[0]
settings = ps.settings
settings.count = 3000
settings.frame_start = 1
settings.frame_end = 180
settings.lifetime = 40
settings.emit_from = 'FACE'
settings.physics_type = 'NEWTON'
settings.mass = 0.01
settings.normal_factor = 0
settings.factor_random = 0.2
settings.effector_weights.gravity = 1.0

# Rain drop object
bpy.ops.mesh.primitive_cylinder_add(radius=0.005, depth=0.15, location=(10, 10, 10))
raindrop = bpy.context.active_object
raindrop.name = "Raindrop"
rain_mat = make_grey_mat("RainMat", 0.7, 0.1)
raindrop.data.materials.append(rain_mat)
raindrop.hide_render = False

settings.render_type = 'OBJECT'
settings.instance_object = raindrop

# ── COLOR MANAGEMENT (B/W) ──────────────────────────────────
scene.view_settings.look = 'AgX - High Contrast'

# ── Save .blend ──────────────────────────────────────────────
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print(f"[SCENE] Saved: {BLEND_PATH}")

# ── Test render ──────────────────────────────────────────────
import time
scene.render.resolution_percentage = 50
scene.frame_set(60)  # early push where Tadeo will stand
test_path = os.path.join(OUT_DIR, "evidencia", "alley_test.png")
scene.render.filepath = test_path
t0 = time.time()
bpy.ops.render.render(write_still=True)
elapsed = time.time() - t0
print(f"[SCENE] Test render: {test_path} in {elapsed:.2f}s")
