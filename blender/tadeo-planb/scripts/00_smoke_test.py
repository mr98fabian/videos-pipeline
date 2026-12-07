"""Smoke test: headless EEVEE render of a cube + light + camera."""
import bpy
import os
import time

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "evidencia")
os.makedirs(OUT_DIR, exist_ok=True)

# Clear default scene
bpy.ops.wm.read_factory_settings(use_empty=True)

# Add cube
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
cube = bpy.context.active_object
mat = bpy.data.materials.new("TestMat")
mat.use_nodes = True
mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.5, 0.5, 0.5, 1)
cube.data.materials.append(mat)

# Add ground plane
bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, 0))

# Add light
bpy.ops.object.light_add(type='POINT', location=(2, -2, 3))
bpy.context.active_object.data.energy = 100

# Add camera
bpy.ops.object.camera_add(location=(3, -3, 2))
cam = bpy.context.active_object
cam.rotation_euler = (1.1, 0, 0.78)
bpy.context.scene.camera = cam

# EEVEE settings
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 50  # half res for smoke test
scene.render.image_settings.file_format = 'PNG'

out_path = os.path.join(OUT_DIR, "smoke_test.png")
scene.render.filepath = out_path

t0 = time.time()
bpy.ops.render.render(write_still=True)
elapsed = time.time() - t0

print(f"[SMOKE] Render OK: {out_path}")
print(f"[SMOKE] Time: {elapsed:.2f}s")
print(f"[SMOKE] Resolution: {scene.render.resolution_x}x{scene.render.resolution_y} @ {scene.render.resolution_percentage}%")
