"""CPU-only Blender still life: ceramic vase with stylized flowers.

Exports an editable .blend and a web-ready .glb model (pass -- --render for PNG).

Run with:
    blender --background --python vase/vase.py
    blender --background --python vase/vase.py -- --dark
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DARK = "--dark" in ARGS
DO_RENDER = "--render" in ARGS
SUFFIX = "-dark" if DARK else ""


def make_material(name, color, roughness=0.5, metallic=0.0, coat=0.0):
    material = bpy.data.materials.new(name=name)
    if material.node_tree is None:
        material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.18
    return material


def shade_smooth(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = True


def point_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_area_light(name, location, target, energy, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name=name, type="AREA")
    data.energy = energy
    data.size = size
    data.color = color
    light = bpy.data.objects.new(name=name, object_data=data)
    bpy.context.collection.objects.link(light)
    light.location = location
    point_at(light, target)
    return light


def add_lathe(name, profile, segments=72, material=None):
    """Revolve a list of (radius, height) pairs around Z to make a hollow vessel."""
    verts = []
    for r, z in profile:
        for i in range(segments):
            angle = 2 * math.pi * i / segments
            verts.append((r * math.cos(angle), r * math.sin(angle), z))

    faces = []
    for j in range(len(profile) - 1):
        for i in range(segments):
            nxt = (i + 1) % segments
            faces.append((j * segments + i, j * segments + nxt,
                          (j + 1) * segments + nxt, (j + 1) * segments + i))

    # Cap the flat bottom of the outer wall.
    center_index = len(verts)
    verts.append((0.0, 0.0, profile[0][1]))
    for i in range(segments):
        nxt = (i + 1) % segments
        faces.append((center_index, nxt, i))

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if material:
        obj.data.materials.append(material)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    shade_smooth(obj)
    return obj


def add_stem(name, points, radius, material):
    curve = bpy.data.curves.new(name=name, type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 4
    curve.resolution_u = 16
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for bp, co in zip(spline.bezier_points, points):
        bp.co = co
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj


def add_sphere(name, location, scale, material, segments=32, rings=16, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments, ring_count=rings, radius=1.0, location=location, rotation=rotation
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(material)
    shade_smooth(obj)
    return obj


def add_flower(name, center, normal, petal_mat, center_mat, petals=6, petal_size=0.17):
    """A stylized flower whose petals radiate around a center, facing `normal`."""
    normal = Vector(normal).normalized()
    rot_quat = Vector((0, 0, 1)).rotation_difference(normal)
    center = Vector(center)

    # Center button.
    add_sphere(
        f"{name} Center", center + normal * 0.03,
        (0.09, 0.09, 0.055), center_mat, segments=24, rings=12,
        rotation=rot_quat.to_euler(),
    )

    tangent = normal.orthogonal().normalized()
    bitangent = normal.cross(tangent).normalized()
    for i in range(petals):
        angle = 2 * math.pi * i / petals
        radial = tangent * math.cos(angle) + bitangent * math.sin(angle)
        tangential = normal.cross(radial)
        petal_pos = center + radial * petal_size * 0.72 + normal * 0.015
        petal = add_sphere(
            f"{name} Petal {i+1}", petal_pos,
            (petal_size * 0.85, petal_size * 0.52, 0.035), petal_mat,
            segments=24, rings=12,
        )
        # Local X along radial, local Z along the flower normal.
        basis = Matrix((radial, tangential, normal)).transposed()
        petal.rotation_euler = basis.to_euler()


def add_cyclorama(material):
    """Seamless studio sweep: flat floor curving up into a back wall."""
    profile = [(-6.0, 0.0), (1.4, 0.0)]
    radius = 1.6
    for k in range(1, 17):
        t = (math.pi / 2) * k / 16
        profile.append((1.4 + radius * math.sin(t), radius - radius * math.cos(t)))
    profile.append((3.0, 7.0))

    verts = []
    for y, z in profile:
        verts.append((-9.0, y, z))
        verts.append((9.0, y, z))
    faces = []
    for j in range(len(profile) - 1):
        faces.append((2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2))
    mesh = bpy.data.meshes.new("Cyclorama")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("Cyclorama", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    shade_smooth(obj)
    return obj


# --- Scene setup -----------------------------------------------------------
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.render.resolution_x = 960
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = os.path.join(OUT_DIR, f"render{SUFFIX}.png")

if scene.world is None:
    scene.world = bpy.data.worlds.new("World")
if scene.world.node_tree is None:
    scene.world.use_nodes = True
bg = scene.world.node_tree.nodes.get("Background")

if DARK:
    # Moody charcoal palette; lighting and world are kept identical to the
    # light theme so cast shadows match exactly.
    bg.inputs["Color"].default_value = (0.30, 0.29, 0.28, 1.0)
    bg.inputs["Strength"].default_value = 0.45
    backdrop_mat = make_material("Backdrop", (0.055, 0.060, 0.072), roughness=0.88)
    walnut_mat = make_material("Walnut", (0.16, 0.09, 0.055), roughness=0.40, coat=0.20)
    vase_mat = make_material("Terracotta Glaze", (0.68, 0.34, 0.24), roughness=0.26, coat=0.45)
    stem_mat = make_material("Sage Stem", (0.28, 0.44, 0.28), roughness=0.65)
    leaf_mat = make_material("Sage Leaf", (0.36, 0.52, 0.34), roughness=0.60)
    coral_mat = make_material("Coral Petal", (0.95, 0.40, 0.32), roughness=0.50)
    butter_mat = make_material("Butter Petal", (0.98, 0.76, 0.34), roughness=0.50)
    center_mat = make_material("Flower Center", (0.35, 0.24, 0.12), roughness=0.75)
    block_a_mat = make_material("Block Sand", (0.42, 0.38, 0.32), roughness=0.70)
    block_b_mat = make_material("Block Slate", (0.16, 0.21, 0.25), roughness=0.55)
else:
    # Warm cream studio, terracotta glaze, walnut, sage, coral, butter.
    bg.inputs["Color"].default_value = (0.30, 0.29, 0.28, 1.0)
    bg.inputs["Strength"].default_value = 0.45
    backdrop_mat = make_material("Backdrop", (0.82, 0.78, 0.72), roughness=0.92)
    walnut_mat = make_material("Walnut", (0.24, 0.14, 0.09), roughness=0.45, coat=0.15)
    vase_mat = make_material("Terracotta Glaze", (0.68, 0.34, 0.24), roughness=0.32, coat=0.35)
    stem_mat = make_material("Sage Stem", (0.24, 0.38, 0.25), roughness=0.65)
    leaf_mat = make_material("Sage Leaf", (0.32, 0.46, 0.30), roughness=0.60)
    coral_mat = make_material("Coral Petal", (0.90, 0.42, 0.34), roughness=0.55)
    butter_mat = make_material("Butter Petal", (0.94, 0.76, 0.36), roughness=0.55)
    center_mat = make_material("Flower Center", (0.35, 0.24, 0.12), roughness=0.75)
    block_a_mat = make_material("Block Sand", (0.76, 0.69, 0.58), roughness=0.70)
    block_b_mat = make_material("Block Slate", (0.30, 0.36, 0.40), roughness=0.60)

add_cyclorama(backdrop_mat)

# Rounded wooden coaster under the vase.
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.72, depth=0.07, location=(0, 0, 0.035))
coaster = bpy.context.active_object
coaster.name = "Coaster"
coaster.data.materials.append(walnut_mat)
bevel = coaster.modifiers.new("Bevel", type="BEVEL")
bevel.width = 0.015
bevel.segments = 3
shade_smooth(coaster)

# Hollow ceramic vase with a softly flared lip.
vase_profile = [
    (0.30, 0.00), (0.40, 0.00), (0.45, 0.04), (0.52, 0.22),
    (0.57, 0.55), (0.55, 0.90), (0.46, 1.22), (0.33, 1.48),
    (0.27, 1.62), (0.27, 1.70), (0.30, 1.74), (0.29, 1.77),
    (0.25, 1.77), (0.23, 1.72), (0.23, 1.60), (0.29, 1.42),
    (0.40, 1.10), (0.46, 0.70), (0.42, 0.30), (0.30, 0.12),
    (0.001, 0.10),
]
vase = add_lathe("Vase", vase_profile, material=vase_mat)
vase.location.z = 0.07

# Stems emerging from the vase mouth (z ~= 1.84).
add_stem(
    "Stem Tall",
    [(0.02, 0.0, 1.25), (-0.08, 0.02, 1.85), (-0.32, 0.06, 2.45), (-0.48, 0.10, 2.88)],
    0.022, stem_mat,
)
add_stem(
    "Stem Right",
    [(0.04, -0.02, 1.25), (0.12, -0.04, 1.85), (0.36, -0.10, 2.26), (0.58, -0.14, 2.55)],
    0.020, stem_mat,
)
add_stem(
    "Stem Short",
    [(-0.02, 0.04, 1.25), (-0.02, 0.08, 1.85), (0.06, 0.14, 2.18), (0.14, 0.18, 2.36)],
    0.018, stem_mat,
)

# Open coral flower at the top of the tall stem.
add_flower(
    "Coral Bloom", (-0.48, 0.10, 2.90), (-0.35, -0.45, 0.82),
    coral_mat, center_mat, petals=7, petal_size=0.20,
)

# Butter-yellow bloom on the right stem, angled toward the camera.
add_flower(
    "Butter Bloom", (0.58, -0.14, 2.57), (0.45, -0.55, 0.70),
    butter_mat, center_mat, petals=6, petal_size=0.17,
)

# Small coral bud on the short stem.
add_sphere("Bud", (0.14, 0.18, 2.40), (0.10, 0.10, 0.14), coral_mat, segments=24, rings=12)

# A few stylized leaves along the stems.
leaf_specs = [
    ((-0.20, 0.04, 2.22), (0.16, 0.09, 0.025), (0.2, -0.6, -0.4)),
    ((-0.15, 0.04, 2.05), (0.14, 0.08, 0.025), (-0.3, 0.5, 2.6)),
    ((0.26, -0.08, 2.10), (0.15, 0.08, 0.025), (0.1, 0.5, -0.5)),
    ((0.04, 0.12, 2.02), (0.13, 0.07, 0.025), (-0.2, -0.4, 0.8)),
]
for idx, (pos, scale, rot) in enumerate(leaf_specs, 1):
    add_sphere(f"Leaf {idx}", pos, scale, leaf_mat, segments=24, rings=12, rotation=rot)

# Small stacked blocks to balance the composition on the right.
bpy.ops.mesh.primitive_cube_add(size=1, location=(1.25, 0.25, 0.16))
block_a = bpy.context.active_object
block_a.name = "Block Sand"
block_a.scale = (0.62, 0.62, 0.32)
block_a.rotation_euler.z = math.radians(18)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
b_a_bevel = block_a.modifiers.new("Bevel", type="BEVEL")
b_a_bevel.width = 0.03
b_a_bevel.segments = 3
block_a.data.materials.append(block_a_mat)

bpy.ops.mesh.primitive_cube_add(size=1, location=(1.20, 0.28, 0.43))
block_b = bpy.context.active_object
block_b.name = "Block Slate"
block_b.scale = (0.46, 0.46, 0.22)
block_b.rotation_euler.z = math.radians(-12)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
b_b_bevel = block_b.modifiers.new("Bevel", type="BEVEL")
b_b_bevel.width = 0.025
b_b_bevel.segments = 3
block_b.data.materials.append(block_b_mat)

# Studio lighting -- identical for both themes so shadows match.
add_area_light("Key", (-3.8, -3.2, 5.2), (0, 0, 1.6), 750, 3.5, (1.0, 0.95, 0.88))
add_area_light("Fill", (4.6, -2.4, 2.8), (0, 0, 1.5), 220, 4.5, (0.85, 0.91, 1.0))
add_area_light("Rim", (1.2, 3.4, 4.4), (0, 0, 1.8), 480, 2.5, (1.0, 0.92, 0.82))

# Camera.
bpy.ops.object.camera_add(location=(3.6, -5.4, 2.9))
camera = bpy.context.active_object
camera.name = "Camera"
camera.data.lens = 55
point_at(camera, (0.15, 0.0, 1.45))
scene.camera = camera

blend_name = f"vase{SUFFIX}.blend"
render_name = f"render{SUFFIX}.png"

# Save the full editable scene (with cyclorama, lights and camera) first.
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, blend_name))
if DO_RENDER:
    bpy.ops.render.render(write_still=True)

# One canonical web model is enough: light/dark only changes materials, which
# the viewer's own lighting overrides. Export it from the light theme only.
if not DARK:
    bpy.data.objects.remove(bpy.data.objects["Cyclorama"], do_unlink=True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT_DIR, "vase.glb"),
        export_format="GLB",
        export_apply=True,
        export_materials="EXPORT",
    )
    print("Saved", blend_name, "and vase.glb in", OUT_DIR)
else:
    print("Saved", blend_name, "in", OUT_DIR)
