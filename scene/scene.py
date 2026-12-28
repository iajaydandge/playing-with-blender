"""Build and render a simple studio still life in Blender.

Exports an editable .blend and a web-ready .glb model (pass -- --render for PNG).

Run with:
    blender --background --python scene/scene.py
"""

import math
import os
import sys

import bpy
from mathutils import Vector

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DO_RENDER = "--render" in ARGS


def make_material(name, color, metallic=0.0, roughness=0.4):
    material = bpy.data.materials.new(name=name)
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return material


def point_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_area_light(name, location, target, energy, size, color=(1.0, 1.0, 1.0)):
    data = bpy.data.lights.new(name=name, type="AREA")
    data.energy = energy
    data.size = size
    data.color = color
    light = bpy.data.objects.new(name=name, object_data=data)
    bpy.context.collection.objects.link(light)
    light.location = location
    point_at(light, target)
    return light


# Start from an empty scene.
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.render.resolution_x = 800
scene.render.resolution_y = 600
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = os.path.join(OUT_DIR, "render.png")

# World background.
if scene.world is None:
    scene.world = bpy.data.worlds.new("World")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.16, 0.18, 0.22, 1.0)
bg.inputs["Strength"].default_value = 0.8

floor_mat = make_material("Floor", (0.24, 0.26, 0.30), roughness=0.75)
pedestal_mat = make_material("Pedestal", (0.88, 0.86, 0.82), roughness=0.45)
sphere_mat = make_material("Teal Sphere", (0.10, 0.66, 0.68), metallic=0.35, roughness=0.22)
accent_mat = make_material("Coral Accent", (0.92, 0.38, 0.28), metallic=0.15, roughness=0.30)

# Ground plane.
bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
plane = bpy.context.active_object
plane.name = "Floor"
plane.data.materials.append(floor_mat)

# Beveled pedestal.
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.4))
pedestal = bpy.context.active_object
pedestal.name = "Pedestal"
pedestal.scale = (2.0, 2.0, 0.8)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bevel = pedestal.modifiers.new(name="Bevel", type="BEVEL")
bevel.width = 0.08
bevel.segments = 3
pedestal.data.materials.append(pedestal_mat)

# Main sphere resting on the pedestal.
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=0.7, location=(0, 0, 1.5))
sphere = bpy.context.active_object
sphere.name = "Sphere"
sphere.data.materials.append(sphere_mat)
bpy.ops.object.shade_smooth()

# Small accent sphere and tilted torus.
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.24, location=(-0.65, -0.55, 1.04))
accent = bpy.context.active_object
accent.name = "Accent Sphere"
accent.data.materials.append(accent_mat)
bpy.ops.object.shade_smooth()

bpy.ops.mesh.primitive_torus_add(
    major_segments=64,
    minor_segments=16,
    major_radius=0.28,
    minor_radius=0.08,
    location=(0.62, 0.45, 1.08),
    rotation=(math.radians(70), math.radians(20), 0),
)
torus = bpy.context.active_object
torus.name = "Accent Ring"
torus.data.materials.append(accent_mat)
bpy.ops.object.shade_smooth()

# Three-point-ish studio lighting.
add_area_light("Key Light", (3.5, -4.0, 5.0), (0, 0, 1.0), energy=600, size=3.0, color=(1.0, 0.96, 0.90))
add_area_light("Fill Light", (-4.0, -2.0, 2.5), (0, 0, 1.0), energy=180, size=4.0, color=(0.80, 0.88, 1.0))
add_area_light("Rim Light", (0.5, 4.0, 4.0), (0, 0, 1.2), energy=350, size=2.0, color=(1.0, 0.92, 0.85))

# Camera.
bpy.ops.object.camera_add(location=(4.2, -5.2, 3.2))
camera = bpy.context.active_object
camera.name = "Camera"
camera.data.lens = 50
point_at(camera, (0, 0, 1.0))
scene.camera = camera

# Save the .blend file and export GLB (render only when --render is passed).
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "scene.blend"))
if DO_RENDER:
    bpy.ops.render.render(write_still=True)
bpy.data.objects.remove(bpy.data.objects["Floor"], do_unlink=True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(OUT_DIR, "scene.glb"),
    export_format="GLB",
    export_apply=True,
    export_materials="EXPORT",
)
print("Saved scene.blend and scene.glb in", OUT_DIR)
