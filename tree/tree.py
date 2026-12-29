"""Procedural wind-reactive tree with rich bark & serrated leaf textures for live lifecycle.

Generates one Space Colonization branching skeleton with tileable multi-octave FBM
wood bark albedo/normal/roughness maps and serrated veined leaf albedo/alpha/normal/
roughness maps packed into GLB, plus continuous fork wind weights (`COLOR_0`) and
per-leaf GPU lifecycle UV coordinates (`TEXCOORD_1`).

Outputs in tree/:
  - tree.glb    Draco GLB (Bark + unified Canopy for live GPU lifecycle)
  - tree.blend  editable Blender scene

Run with:
    blender --background --python tree/tree.py
"""

import math
import os
import time

import bpy
import numpy as np

OUT_DIR = os.path.dirname(os.path.abspath(__file__))

LOBE_SPECS = [
    ((0.00, 0.00, 2.95), (1.15, 1.15, 0.65), 0.78),
    ((0.00, 0.00, 3.48), (1.42, 1.36, 0.85), 1.12),
    ((0.04, 0.04, 4.12), (1.46, 1.36, 0.76), 1.24),
    ((1.55, 0.12, 2.60), (1.22, 1.10, 0.68), 1.12),
    ((-1.52, -0.18, 2.58), (1.22, 1.10, 0.68), 1.12),
    ((0.75, 1.38, 2.62), (1.16, 1.10, 0.68), 1.05),
    ((-0.78, 1.34, 2.60), (1.16, 1.10, 0.68), 1.05),
    ((0.72, -1.36, 2.60), (1.16, 1.10, 0.68), 1.05),
    ((-0.76, -1.34, 2.58), (1.16, 1.10, 0.68), 1.05),
    ((1.22, 0.55, 3.40), (1.08, 1.02, 0.74), 0.92),
    ((-1.18, -0.45, 3.38), (1.08, 1.02, 0.74), 0.92),
    ((-0.45, 1.14, 3.44), (1.08, 1.02, 0.74), 0.90),
    ((0.35, -1.14, 3.38), (1.08, 1.02, 0.74), 0.90),
]

SHED_TEX_SIZE = 128


def skirt_floor_z(x, y):
    """Undulating horizontal-ish lower leaf outline with an arched opening around the trunk fork."""
    r_xy = math.hypot(x, y)
    wave = (
        0.13 * math.sin(1.85 * x + 0.4) * math.cos(1.75 * y - 0.55)
        + 0.06 * math.sin(3.3 * x - 2.1 * y)
    )
    fork_arch = 0.18 * max(0.0, 1.0 - r_xy / 0.85)
    outer_slope = -0.06 * max(0.0, (r_xy - 1.20) / 1.15)
    return 2.04 + wave + fork_arch + outer_slope


def normalize(v, axis=-1):
    n = np.linalg.norm(v, axis=axis, keepdims=True)
    return v / np.maximum(n, 1e-12)


def trunk_sway_at_z(z):
    # Keep sturdy lower/main trunk grounded; flex gently only high inside upper canopy
    t = np.clip((np.asarray(z, dtype=np.float64) - 1.65) / 3.15, 0.0, 1.0)
    s = t * t * (3.0 - 2.0 * t)
    return np.power(s, 1.85)


def periodic_fbm(w, h, octaves, base_u, base_v, seed=11):
    """Smooth tileable 2D FBM noise in pure NumPy via bilinear upsampling."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), dtype=np.float64)
    amp = 0.5
    total_amp = 0.0
    yy = np.arange(h, dtype=np.float64)[:, None]
    xx = np.arange(w, dtype=np.float64)[None, :]
    for oct_idx in range(octaves):
        gu = max(2, base_u * (1 << oct_idx))
        gv = max(2, base_v * (1 << oct_idx))
        grid = rng.random((gv, gu))
        fu = (xx / w) * gu
        fv = (yy / h) * gv
        x0 = np.floor(fu).astype(np.int32) % gu
        y0 = np.floor(fv).astype(np.int32) % gv
        x1 = (x0 + 1) % gu
        y1 = (y0 + 1) % gv
        tx = fu - np.floor(fu)
        ty = fv - np.floor(fv)
        tx = tx * tx * (3.0 - 2.0 * tx)
        ty = ty * ty * (3.0 - 2.0 * ty)
        v00 = grid[y0, x0]
        v10 = grid[y0, x1]
        v01 = grid[y1, x0]
        v11 = grid[y1, x1]
        val = (v00 * (1 - tx) + v10 * tx) * (1 - ty) + (v01 * (1 - tx) + v11 * tx) * ty
        out += amp * val
        total_amp += amp
        amp *= 0.5
    return out / max(total_amp, 1e-6)


def height_to_normal_rgba(height, strength=4.5):
    h_u = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    h_v = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    nx = -h_u * strength
    ny = -h_v * strength
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    rgba = np.ones((*height.shape, 4), dtype=np.float32)
    rgba[..., 0] = 0.5 + 0.5 * nx * inv
    rgba[..., 1] = 0.5 + 0.5 * ny * inv
    rgba[..., 2] = 0.5 + 0.5 * nz * inv
    return rgba


def make_packed_image(name, rgba, colorspace="Non-Color"):
    h, w, _ = rgba.shape
    img = bpy.data.images.new(name=name, width=w, height=h, alpha=True, float_buffer=False)
    img.colorspace_settings.name = colorspace
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    return img


def build_wood_textures(w=512, h=1024):
    """Tileable organic living tree bark (broken plates & crevices, no straight cut-wood stripes)."""
    fbm_plates = periodic_fbm(w, h, octaves=5, base_u=14, base_v=12, seed=101)
    fbm_fissure = periodic_fbm(w, h, octaves=4, base_u=10, base_v=6, seed=202)
    fbm_grain = periodic_fbm(w, h, octaves=4, base_u=28, base_v=20, seed=307)
    fbm_lichen = periodic_fbm(w, h, octaves=3, base_u=6, base_v=6, seed=409)

    fissure = 1.0 - np.abs(fbm_fissure * 2.0 - 1.0)
    height = np.clip(0.42 * (1.0 - np.power(fissure, 1.5)) + 0.38 * fbm_plates + 0.20 * fbm_grain, 0.0, 1.0)

    # Organic weathered outer bark tones + subtle moss/lichen flecks
    deep = np.array([0.088, 0.066, 0.048])
    mid = np.array([0.185, 0.144, 0.108])
    ridge = np.array([0.268, 0.218, 0.168])
    moss = np.array([0.142, 0.168, 0.086])

    t1 = np.clip(height / 0.48, 0.0, 1.0)[..., None]
    t2 = np.clip((height - 0.48) / 0.52, 0.0, 1.0)[..., None]
    col = (1.0 - t1) * deep + t1 * mid
    col = np.where(height[..., None] > 0.48, (1.0 - t2) * mid + t2 * ridge, col)

    moss_mask = np.clip((fbm_lichen - 0.63) / 0.22, 0.0, 1.0) * np.clip(height, 0.25, 0.90) * 0.38
    col = (1.0 - moss_mask[..., None]) * col + moss_mask[..., None] * moss

    albedo_rgba = np.ones((h, w, 4), dtype=np.float32)
    albedo_rgba[..., :3] = np.clip(col, 0.0, 1.0)

    norm_rgba = height_to_normal_rgba(height, strength=3.4)

    rough = np.clip(0.96 - 0.14 * height, 0.78, 0.98)
    rough_rgba = np.ones((h, w, 4), dtype=np.float32)
    rough_rgba[..., :3] = rough[..., None]

    return (
        make_packed_image("WoodAlbedo", albedo_rgba, "sRGB"),
        make_packed_image("WoodNormal", norm_rgba, "Non-Color"),
        make_packed_image("WoodRoughness", rough_rgba, "Non-Color"),
    )


def build_leaf_textures(w=256, h=512):
    """Botanical serrated lance-ovate leaf: RGBA grayscale veined albedo+alpha, normal, roughness."""
    # Row 0 (v=0) = petiole base, Row H-1 (v=1) = apex tip
    u = np.linspace(-1.0, 1.0, w)[None, :]
    v = np.linspace(0.0, 1.0, h)[:, None]

    # Exact lance-ovate half-width envelope matching lf_v proportions, serrated along margin
    base_profile = np.sin(math.pi * np.power(np.clip(v, 0.0, 1.0), 0.78))
    serration = 0.045 * np.maximum(0.0, np.sin(v * 26.0 * math.pi)) * np.clip(np.sin(math.pi * v), 0.0, 1.0)
    half_w = 0.92 * base_profile + serration
    # Narrow petiole stalk for bottom 7%
    stalk = np.where(v < 0.07, 0.06, half_w)
    half_w = np.maximum(stalk, np.where(v >= 0.07, half_w, 0.0))

    inside = (np.abs(u) <= half_w) & (v >= 0.005) & (v <= 0.992)
    alpha = np.where(inside, 1.0, 0.0).astype(np.float32)
    # Soft 1-pixel edge anti-aliasing
    edge_dist = half_w - np.abs(u)
    alpha = np.clip(edge_dist / 0.025, 0.0, 1.0) * ((v >= 0.004) & (v <= 0.994))

    # Venation: bright central midrib + curved lateral veins + fine cell mottling
    midrib = np.exp(-((u / 0.042) ** 2)) * np.clip(1.0 - 0.45 * v, 0.25, 1.0)
    vein_coord = (v - 0.38 * np.abs(u) - 0.06 * u * u) * 14.0 * math.pi
    lat_veins = (np.maximum(0.0, np.cos(vein_coord)) ** 8) * np.clip(1.0 - np.abs(u) / np.maximum(half_w, 0.05), 0.0, 1.0)
    mottle = periodic_fbm(w, h, octaves=4, base_u=6, base_v=8, seed=303)

    vein_height = np.clip(0.75 * midrib + 0.32 * lat_veins + 0.08 * mottle, 0.0, 1.0)
    # Neutral high-value albedo so per-leaf GLSL color multiplies cleanly without turning muddy
    lum = np.clip(0.84 + 0.16 * midrib + 0.08 * lat_veins - 0.09 * (1.0 - mottle), 0.65, 1.0)
    albedo_rgba = np.ones((h, w, 4), dtype=np.float32)
    albedo_rgba[..., 0] = lum
    albedo_rgba[..., 1] = np.clip(lum + 0.04 * midrib, 0.0, 1.0)
    albedo_rgba[..., 2] = np.clip(lum - 0.03 * (1.0 - midrib), 0.0, 1.0)
    albedo_rgba[..., 3] = alpha

    norm_rgba = height_to_normal_rgba(vein_height, strength=4.2)
    rough = np.clip(0.42 + 0.22 * midrib + 0.12 * lat_veins, 0.34, 0.72)
    rough_rgba = np.ones((h, w, 4), dtype=np.float32)
    rough_rgba[..., :3] = rough[..., None]

    return (
        make_packed_image("LeafAlbedo", albedo_rgba, "sRGB"),
        make_packed_image("LeafNormal", norm_rgba, "Non-Color"),
        make_packed_image("LeafRoughness", rough_rgba, "Non-Color"),
    )


def catmull_rom_chain(points, radii, sways, phases, subdiv):
    pts = np.asarray(points, dtype=np.float64)
    rad = np.asarray(radii, dtype=np.float64)
    sw = np.asarray(sways, dtype=np.float64)
    ph = np.asarray(phases, dtype=np.float64)
    if len(pts) == 1:
        return (
            np.vstack([pts[0], pts[0] + np.array([0.0, 0.0, 0.02])]),
            np.array([rad[0], rad[0]]),
            np.array([sw[0], sw[0]]),
            np.array([ph[0], ph[0]]),
        )
    keep = [0]
    for i in range(1, len(pts)):
        if np.linalg.norm(pts[i] - pts[keep[-1]]) > 5e-4:
            keep.append(i)
    pts, rad, sw, ph = pts[keep], rad[keep], sw[keep], ph[keep]
    if len(pts) == 1:
        return (
            np.vstack([pts[0], pts[0] + np.array([0.0, 0.0, 0.02])]),
            np.array([rad[0], rad[0]]),
            np.array([sw[0], sw[0]]),
            np.array([ph[0], ph[0]]),
        )
    if len(pts) == 2:
        ts = np.linspace(0, 1, max(2, subdiv + 1))
        return (
            (1 - ts[:, None]) * pts[0] + ts[:, None] * pts[1],
            (1 - ts) * rad[0] + ts * rad[1],
            (1 - ts) * sw[0] + ts * sw[1],
            (1 - ts) * ph[0] + ts * ph[1],
        )

    def cr_eval(arr):
        ext = np.concatenate([[arr[0] * 2 - arr[1]], arr, [arr[-1] * 2 - arr[-2]]], axis=0)
        out = []
        last = len(ext) - 3
        for i in range(1, len(ext) - 2):
            sub_ts = np.linspace(0, 1, subdiv, endpoint=(i == last))
            if arr.ndim == 2:
                sub_ts = sub_ts[:, None]
            t2, t3 = sub_ts * sub_ts, sub_ts * sub_ts * sub_ts
            a0, a1, a2, a3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
            out.append(0.5 * ((2 * a1) + (-a0 + a2) * sub_ts + (2 * a0 - 5 * a1 + 4 * a2 - a3) * t2 + (-a0 + 3 * a1 - 3 * a2 + a3) * t3))
        return np.concatenate(out, axis=0)

    sp = cr_eval(pts)
    sr = cr_eval(rad)
    ssw = np.clip(cr_eval(sw), 0.0, 1.0)
    sph = cr_eval(ph)
    d = np.linalg.norm(np.diff(sp, axis=0), axis=1)
    good = np.concatenate([[True], d > 4e-4])
    if good.sum() < 2:
        return np.vstack([pts[0], pts[-1] + np.array([0, 0, 0.005])]), np.array([rad[0], rad[-1]]), np.array([sw[0], sw[-1]]), np.array([ph[0], ph[-1]])
    return sp[good], np.maximum(sr[good], 0.0014), ssw[good], sph[good]


def tube_arrays_wind(pts, rads, sways, phases, sides, v_scale=1.15, flare=False, cap=True, furrow=False):
    pts = np.asarray(pts, dtype=np.float64)
    rads = np.asarray(rads, dtype=np.float64)
    sways = np.asarray(sways, dtype=np.float64)
    phases = np.asarray(phases, dtype=np.float64)
    keep = [0]
    for i in range(1, len(pts)):
        if np.linalg.norm(pts[i] - pts[keep[-1]]) > 6e-4:
            keep.append(i)
    pts, rads, sways, phases = pts[keep], rads[keep], sways[keep], phases[keep]
    n = len(pts)
    if n < 2:
        pts = np.vstack([pts[0], pts[0] + np.array([0.0, 0.0, 0.012])])
        rads = np.array([rads[0], rads[0]])
        sways = np.array([sways[0], sways[0]])
        phases = np.array([phases[0], phases[0]])
        n = 2

    arc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    tang = np.zeros_like(pts)
    tang[0] = pts[1] - pts[0]
    tang[-1] = pts[-1] - pts[-2]
    if n > 2:
        tang[1:-1] = pts[2:] - pts[:-2]
    tang = normalize(tang)

    stride = sides + 1
    ang = np.linspace(0.0, 2.0 * math.pi, stride, endpoint=True)
    u_ring = np.linspace(0.0, 1.0, stride, endpoint=True)

    verts, v_uvs, v_cols = [], [], []
    n_prev = None
    for i in range(n):
        t = tang[i]
        if n_prev is None:
            ref = np.array([0.0, 0.0, 1.0]) if abs(t[2]) < 0.92 else np.array([1.0, 0.0, 0.0])
            n_prev = normalize(np.cross(t, ref))
        else:
            n_prev = normalize(n_prev - np.dot(n_prev, t) * t)
        b = np.cross(t, n_prev)
        rr = np.full(stride, max(0.0013, float(rads[i])))
        if flare:
            z = max(0.0, float(pts[i, 2]))
            w = max(0.0, (0.60 - z) / 0.60) ** 1.7
            lobe = np.maximum(0.0, np.cos(5 * ang + 0.4)) ** 2
            rr = rr * (1.0 + 0.58 * w * lobe + 0.18 * w)
        ring = pts[i][None, :] + rr[:, None] * (np.cos(ang)[:, None] * n_prev + np.sin(ang)[:, None] * b)
        verts.append(ring)

        v_coord = np.full(stride, arc[i] * v_scale, dtype=np.float32)
        v_uvs.append(np.column_stack([u_ring.astype(np.float32), v_coord]))

        r_tr = trunk_sway_at_z(ring[:, 2])
        # Bark ambient occlusion: darker root collar & inner forks, sunlit outer limbs
        radial_d = np.hypot(ring[:, 0], ring[:, 1])
        ao_base = np.clip(0.72 + 0.28 * np.clip(ring[:, 2] / 0.55, 0.0, 1.0), 0.72, 1.0)
        ao_crown = np.where((ring[:, 2] > 1.55) & (radial_d < 0.75), 0.80 + 0.20 * (radial_d / 0.75), 1.0)
        ao = ao_base * ao_crown
        col = np.column_stack([
            r_tr,
            np.full(stride, float(np.clip(sways[i], 0.0, 1.0))),
            np.full(stride, float(phases[i] % 1.0)),
            ao,
        ]).astype(np.float32)
        v_cols.append(col)

    verts = np.vstack(verts)
    v_uvs = np.vstack(v_uvs)
    v_cols = np.vstack(v_cols)

    jj = np.arange(n - 1, dtype=np.int32)[:, None]
    ss = np.arange(sides, dtype=np.int32)[None, :]
    a = jj * stride + ss
    b2 = jj * stride + (ss + 1)
    c = (jj + 1) * stride + (ss + 1)
    d = (jj + 1) * stride + ss
    faces = [np.stack([a, b2, c], axis=-1).reshape(-1, 3), np.stack([a, c, d], axis=-1).reshape(-1, 3)]
    if cap:
        cs = np.arange(1, sides - 1, dtype=np.int32)
        bot = np.stack([np.zeros_like(cs), cs + 1, cs], axis=-1)
        top0 = (n - 1) * stride
        top = np.stack([np.full_like(cs, top0), top0 + cs, top0 + cs + 1], axis=-1)
        faces += [bot, top]
    return verts, np.vstack(faces), v_uvs, v_cols


def leaf_template():
    """Wider cupped V-folded blade so serrated alpha cutout trims crisp botanical teeth."""
    raw = np.array([
        (0.0, -0.50, 0.0),
        (-0.155, -0.22, 0.016), (0.0, -0.22, 0.036), (0.155, -0.22, 0.016),
        (-0.220, 0.05, 0.022), (0.0, 0.05, 0.048), (0.220, 0.05, 0.022),
        (-0.145, 0.31, 0.012), (0.0, 0.31, 0.030), (0.145, 0.31, 0.012),
        (0.0, 0.50, -0.016),
    ], dtype=np.float64)
    u = np.clip((raw[:, 0] / 0.44) + 0.5, 0.0, 1.0)
    v = np.clip(raw[:, 1] + 0.5, 0.0, 1.0)
    uv = np.column_stack([u, v]).astype(np.float32)
    tris = np.array([
        (0, 2, 1), (0, 3, 2),
        (1, 2, 5), (1, 5, 4),
        (2, 3, 6), (2, 6, 5),
        (4, 5, 8), (4, 8, 7),
        (5, 6, 9), (5, 9, 8),
        (7, 8, 10), (8, 9, 10),
    ], dtype=np.int32)
    return raw, tris, uv


class WindMeshBuilder:
    def __init__(self):
        self.verts, self.faces, self.uv0, self.uv1, self.cols = [], [], [], [], []
        self.vcount = 0

    def add(self, verts, faces, v_uv0, v_col, v_uv1=None):
        verts = np.asarray(verts, dtype=np.float64)
        faces = np.asarray(faces, dtype=np.int32)
        self.verts.append(verts)
        self.faces.append(faces + self.vcount)
        self.uv0.append(np.asarray(v_uv0, dtype=np.float32))
        if v_uv1 is not None:
            self.uv1.append(np.asarray(v_uv1, dtype=np.float32))
        self.cols.append(np.asarray(v_col, dtype=np.float32))
        self.vcount += len(verts)

    def build(self, name, material):
        all_verts = np.vstack(self.verts)
        all_faces = np.vstack(self.faces)
        flat_indices = all_faces.ravel()
        npoly = len(all_faces)

        mesh = bpy.data.meshes.new(name)
        mesh.vertices.add(len(all_verts))
        mesh.vertices.foreach_set("co", all_verts.astype(np.float32).ravel())
        mesh.loops.add(len(flat_indices))
        mesh.loops.foreach_set("vertex_index", flat_indices)
        mesh.polygons.add(npoly)
        mesh.polygons.foreach_set("loop_start", np.arange(0, npoly * 3, 3, dtype=np.int32))
        mesh.polygons.foreach_set("loop_total", np.full(npoly, 3, dtype=np.int32))
        mesh.polygons.foreach_set("use_smooth", np.ones(npoly, dtype=bool))

        mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", np.vstack(self.uv0)[flat_indices].ravel())
        if self.uv1:
            mesh.uv_layers.new(name="LeafIndex").data.foreach_set("uv", np.vstack(self.uv1)[flat_indices].ravel())
        mesh.color_attributes.new(name="WindData", type="FLOAT_COLOR", domain="CORNER").data.foreach_set(
            "color", np.vstack(self.cols)[flat_indices].ravel()
        )

        mesh.materials.append(material)
        mesh.update()
        mesh.validate(verbose=False, clean_customdata=False)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj


def grow_skeleton(seed=42, n_attract=9200, step=0.07, influence=0.92, kill=0.172, max_iter=140):
    t0 = time.time()
    rng = np.random.default_rng(seed)
    trunk_z = np.arange(0.0, 2.241, step)
    top_t = np.clip((trunk_z - 1.2) / 1.05, 0.0, 1.0)
    trunk_pts = np.column_stack([
        0.045 * np.sin(trunk_z * 1.7) - 0.015 * trunk_z + 0.14 * (top_t ** 1.6),
        0.03 * np.sin(trunk_z * 2.1 + 0.5) + 0.08 * (top_t ** 1.6),
        trunk_z,
    ])
    nodes = list(map(tuple, trunk_pts))
    parents = [-1] + list(range(len(trunk_pts) - 1))
    trunk_end_idx = len(nodes)

    # One visible side branch (half or less trunk girth) branching slightly below leaves into the canopy
    fork_idx = int(np.argmin(np.abs(trunk_pts[:, 2] - 1.50)))
    p_fork = trunk_pts[fork_idx]
    az = math.radians(208.0)
    d_xy = np.array([math.cos(az), math.sin(az), 0.0])
    perp_xy = np.array([-math.sin(az), math.cos(az), 0.0])
    prev_idx = fork_idx
    for st_k in range(1, 10):
        f = st_k / 9.0
        bend = 0.09 * math.sin(f * math.pi * 0.85)
        pos = p_fork + d_xy * (0.76 * (f ** 1.22)) + perp_xy * bend + np.array([0.0, 0.0, 0.72 * (f ** 0.88)])
        nodes.append(tuple(pos))
        parents.append(prev_idx)
        prev_idx = len(nodes) - 1
    scaffold_end_idx = len(nodes)

    centers = np.array([c for c, _, _ in LOBE_SPECS], dtype=np.float64)
    radii_l = np.array([r for _, r, _ in LOBE_SPECS], dtype=np.float64)
    weights = np.array([w for _, _, w in LOBE_SPECS], dtype=np.float64)
    weights /= weights.sum()

    attract = []
    attempts = 0
    while len(attract) < n_attract and attempts < 700000:
        attempts += 1
        li = int(rng.choice(len(LOBE_SPECS), p=weights))
        v = rng.normal(0, 1, size=3)
        v /= np.linalg.norm(v)
        rr = rng.uniform(0.0, 1.0) ** (1.0 / 3.0)
        bump = 1.0 + 0.14 * math.sin(3.1 * v[0] + li) * math.cos(2.7 * v[1] - 0.5 * li) + 0.08 * math.sin(4.0 * v[2] + v[0])
        p = centers[li] + v * (rr * bump) * radii_l[li]
        floor_z = skirt_floor_z(p[0], p[1])
        if p[2] < floor_z - 0.04 or (p[2] < 2.20 and math.hypot(p[0], p[1]) < 0.52):
            continue
        dens = 0.66 + 0.34 * math.sin(2.2 * p[0] + 0.8) * math.cos(2.1 * p[1] - 0.5) * math.sin(2.0 * p[2] + 0.3)
        if rng.uniform(0, 1) < max(0.10, min(1.0, dens)):
            attract.append(tuple(p))
    attract = np.array(attract, dtype=np.float64)
    alive = np.ones(len(attract), dtype=bool)
    up = np.array([0.0, 0.0, 1.0])

    for _ in range(max_iter):
        alive_idx = np.where(alive)[0]
        if len(alive_idx) == 0:
            break
        P = np.array(nodes, dtype=np.float64)
        # Keep the exposed trunk and lower side branch clean until reaching the canopy edge
        elig_idx = np.where(P[:, 2] >= 2.08)[0]
        if len(elig_idx) == 0:
            break
        A = attract[alive_idx]
        best_node = np.full(len(A), -1, dtype=np.int32)
        best_d2 = np.full(len(A), influence * influence, dtype=np.float64)
        for s in range(0, len(elig_idx), 800):
            sub_idx = elig_idx[s:s + 800]
            P_chunk = P[sub_idx]
            d2 = np.sum((A[:, None, :] - P_chunk[None, :, :]) ** 2, axis=2)
            mn = d2.min(axis=1)
            arg = d2.argmin(axis=1)
            closer = mn < best_d2
            best_d2[closer] = mn[closer]
            best_node[closer] = sub_idx[arg[closer]]
        chosen = best_node >= 0
        if not np.any(chosen):
            break
        sel_nodes, inv = np.unique(best_node[chosen], return_inverse=True)
        uvec = normalize(A[chosen] - P[sel_nodes][inv])
        dir_sum = np.zeros((len(sel_nodes), 3))
        np.add.at(dir_sum, inv, uvec)
        mean_p = P[sel_nodes]
        radial_h = normalize(np.column_stack([mean_p[:, 0], mean_p[:, 1], np.zeros(len(sel_nodes))]))
        h_fac = np.clip((2.75 - mean_p[:, 2]) / 1.35, 0.0, 1.0)[:, None]
        dir_sum = dir_sum + up[None, :] * (0.11 - 0.10 * h_fac) + radial_h * (0.18 * h_fac) + rng.normal(0, 0.065, size=dir_sum.shape)
        new_pts = P[sel_nodes] + step * normalize(dir_sum)
        nodes.extend(map(tuple, new_pts))
        parents.extend(int(p) for p in sel_nodes)

        min_d2 = np.full(len(A), np.inf)
        for s in range(0, len(new_pts), 800):
            d2 = np.sum((A[:, None, :] - new_pts[None, s:s + 800, :]) ** 2, axis=2)
            min_d2 = np.minimum(min_d2, d2.min(axis=1))
        alive[alive_idx[min_d2 < kill * kill]] = False

    nodes = np.array(nodes, dtype=np.float64)
    parents = np.array(parents, dtype=np.int32)
    n_nodes = len(nodes)
    children = [[] for _ in range(n_nodes)]
    for i in range(1, n_nodes):
        children[parents[i]].append(i)
    child_count = np.array([len(c) for c in children], dtype=np.int32)

    r = np.zeros(n_nodes, dtype=np.float64)
    for i in range(n_nodes - 1, -1, -1):
        r[i] = 0.0032 if not children[i] else float(np.sum(np.power(r[children[i]], 2.42))) ** (1.0 / 2.42)
    r *= (0.235 / r[0])
    for i in range(1, n_nodes):
        if i < trunk_end_idx:
            # Major trunk stays sturdy with gentle taper right up into the canopy
            r[i] = max(0.0022, min(r[i], r[parents[i]] * 0.986))
        elif i < scaffold_end_idx:
            # Single exposed side branch stays under half trunk girth
            if parents[i] == fork_idx:
                r[i] = max(0.0022, min(r[i], r[fork_idx] * 0.45))
            else:
                r[i] = max(0.0022, min(r[i], r[parents[i]] * 0.968))
        else:
            taper = 0.942 if r[parents[i]] > 0.045 else 0.912
            r[i] = max(0.0022, min(r[i], r[parents[i]] * taper))

    node_sway = np.zeros(n_nodes, dtype=np.float64)
    for i in range(1, n_nodes):
        p = parents[i]
        seg_len = float(np.linalg.norm(nodes[i] - nodes[p]))
        flex = min(1.0, max(0.06, 0.028 / max(float(r[i]), 0.004)))
        node_sway[i] = node_sway[p] + seg_len * flex
    if node_sway.max() > 0:
        node_sway = np.clip(node_sway / np.quantile(node_sway, 0.985), 0.0, 1.0)

    node_phase = (0.5 + 0.22 * np.sin(0.95 * nodes[:, 0] + 0.7 * nodes[:, 1]) + 0.14 * np.cos(0.8 * nodes[:, 2] - 0.6 * nodes[:, 0])) % 1.0
    print(f"[Skeleton] {time.time() - t0:.2f}s nodes={n_nodes} r0={r[0]:.3f}m Zmax={nodes[:, 2].max():.2f}m", flush=True)
    return nodes, parents, r, child_count, node_sway, node_phase


def build_architecture(nodes, parents, radii, child_count, node_sway, node_phase, seed=99, spacing=0.038):
    t0 = time.time()
    rng = np.random.default_rng(seed)
    bark_v, bark_f, bark_uv, bark_col = [], [], [], []
    vcnt = 0
    n_nodes = len(nodes)
    children = [[] for _ in range(n_nodes)]
    for i in range(1, n_nodes):
        children[parents[i]].append(i)
    for ch in children:
        if len(ch) > 1:
            ch.sort(key=lambda idx: float(radii[idx]), reverse=True)

    chains = []
    for i in range(n_nodes):
        p = parents[i]
        if not ((p >= 0) and (children[p][0] == i)):
            chain = [p, i] if p >= 0 else [i]
            cur = i
            while children[cur]:
                cur = children[cur][0]
                chain.append(cur)
            chains.append(chain)

    n_term = []
    for chain in chains:
        is_root = chain[0] == 0
        pts = nodes[chain]
        rads = radii[chain].copy()
        sws = node_sway[chain].copy()
        phs = node_phase[chain].copy()
        if not is_root:
            rads[0] = min(float(rads[0]) * 0.96, float(rads[1]) * 1.12)
        max_r = float(np.max(rads))
        if max_r >= 0.075:
            sides, subdiv = 20, 2
        elif max_r >= 0.032:
            sides, subdiv = 12, 2
        elif max_r >= 0.013:
            sides, subdiv = 8, 1
        elif max_r >= 0.0055:
            sides, subdiv = 5, 1
        else:
            sides, subdiv = 4, 1
        spts, srads, ssws, sphs = catmull_rom_chain(pts, rads, sws, phs, subdiv)
        is_tip = child_count[chain[-1]] == 0
        tip_floor = skirt_floor_z(float(spts[-1, 0]), float(spts[-1, 1]))
        if is_tip and spts[-1, 2] > tip_floor and rads[-1] < 0.026:
            tan_end = normalize(spts[-1] - spts[max(0, len(spts) - 2)])
            ext = rng.uniform(0.05, 0.11)
            ext_pts = np.array([spts[-1] + tan_end * ext * u + np.array([0, 0, -0.020 * u * u]) for u in (0.5, 1.0)])
            spts = np.vstack([spts, ext_pts])
            srads = np.concatenate([srads, [srads[-1] * 0.75, 0.0020]])
            ssws = np.concatenate([ssws, [min(1.0, ssws[-1] + 0.04), min(1.0, ssws[-1] + 0.08)]])
            sphs = np.concatenate([sphs, [sphs[-1], sphs[-1]]])

        tv, tf, tuv, tcol = tube_arrays_wind(spts, srads, ssws, sphs, sides=sides, flare=is_root, cap=True, furrow=is_root)
        bark_v.append(tv)
        bark_f.append(tf + vcnt)
        bark_uv.append(tuv)
        bark_col.append(tcol)
        vcnt += len(tv)
        if is_tip and spts[-1, 2] > tip_floor and rads[-1] < 0.026:
            n_term.append((spts, ssws, sphs))

    # Sinuous soil-hugging roots that flare smoothly and dive below z=0
    for k in range(6):
        a = k * (2 * math.pi / 6) + rng.uniform(-0.18, 0.18)
        L = rng.uniform(0.68, 0.95)
        bend = rng.uniform(-0.24, 0.24)
        dir_xy = np.array([math.cos(a), math.sin(a), 0.0])
        perp_xy = np.array([-math.sin(a), math.cos(a), 0.0])
        rpts = np.array([
            dir_xy * 0.09 + np.array([0, 0, 0.15]),
            dir_xy * (L * 0.28) + perp_xy * (bend * 0.25) + np.array([0, 0, 0.070]),
            dir_xy * (L * 0.56) + perp_xy * (bend * 0.70) + np.array([0, 0, 0.018]),
            dir_xy * (L * 0.80) + perp_xy * (bend * 0.95) + np.array([0, 0, -0.008]),
            dir_xy * L + perp_xy * bend + np.array([0, 0, -0.028]),
        ])
        spts_r, srads_r, _, _ = catmull_rom_chain(rpts, [0.105, 0.068, 0.038, 0.018, 0.008], [0.0] * 5, [0.0] * 5, 2)
        tv, tf, tuv, tcol = tube_arrays_wind(spts_r, srads_r, np.zeros(len(spts_r)), np.zeros(len(spts_r)), sides=10, cap=True)
        bark_v.append(tv)
        bark_f.append(tf + vcnt)
        bark_uv.append(tuv)
        bark_col.append(tcol)
        vcnt += len(tv)

        if k % 2 == 0:
            fork_p = rpts[2]
            fa = a + (0.48 if rng.random() > 0.5 else -0.48)
            fdir = np.array([math.cos(fa), math.sin(fa), 0.0])
            fpts = np.array([
                fork_p,
                fork_p + fdir * 0.16 + np.array([0, 0, -0.014]),
                fork_p + fdir * 0.30 + np.array([0, 0, -0.032]),
            ])
            tv, tf, tuv, tcol = tube_arrays_wind(fpts, [0.028, 0.015, 0.006], [0.0] * 3, [0.0] * 3, sides=7, cap=True)
            bark_v.append(tv)
            bark_f.append(tf + vcnt)
            bark_uv.append(tuv)
            bark_col.append(tcol)
            vcnt += len(tv)

    shoots = []
    # Two small random epicormic sprout twigs on the middle trunk with a few leaves
    for z_mid, yaw_deg, L_mid in ((0.94, -48.0, 0.25), (1.26, 138.0, 0.19)):
        idx_m = int(np.argmin(np.abs(nodes[:21, 2] - z_mid)))
        p0 = nodes[idx_m]
        ya = math.radians(yaw_deg)
        d_xy = np.array([math.cos(ya), math.sin(ya), 0.0])
        mpts = np.array([
            p0 + d_xy * (radii[idx_m] * 0.65),
            p0 + d_xy * (radii[idx_m] * 0.65 + L_mid * 0.55) + np.array([0, 0, 0.055]),
            p0 + d_xy * (radii[idx_m] * 0.65 + L_mid) + np.array([0, 0, 0.095]),
        ])
        msw = np.array([node_sway[idx_m], min(1.0, node_sway[idx_m] + 0.04), min(1.0, node_sway[idx_m] + 0.08)])
        mph = np.full(3, node_phase[idx_m])
        tv, tf, tuv, tcol = tube_arrays_wind(mpts, [0.012, 0.005, 0.0020], msw, mph, sides=6, cap=True)
        bark_v.append(tv)
        bark_f.append(tf + vcnt)
        bark_uv.append(tuv)
        bark_col.append(tcol)
        vcnt += len(tv)
        shoots.append((mpts, msw, mph, 0.0022, True))
    for spts, ssws, sphs in n_term:
        seg_pts, seg_sw, seg_ph = [spts[-1]], [ssws[-1]], [sphs[-1]]
        acc = 0.0
        for k in range(len(spts) - 1, 0, -1):
            acc += float(np.linalg.norm(spts[k] - spts[k - 1]))
            seg_pts.append(spts[k - 1])
            seg_sw.append(ssws[k - 1])
            seg_ph.append(sphs[k - 1])
            if acc >= 0.27:
                break
        seg_pts = np.array(seg_pts[::-1])
        seg_sw = np.array(seg_sw[::-1])
        seg_ph = np.array(seg_ph[::-1])
        shoots.append((seg_pts, seg_sw, seg_ph, 0.0023, False))

        n_side = int(rng.choice([1, 2, 2]))
        tan_end = normalize(seg_pts[-1] - seg_pts[0])
        ref = np.array([1.0, 0.0, 0.0]) if abs(tan_end[0]) < 0.85 else np.array([0.0, 1.0, 0.0])
        n0 = normalize(np.cross(tan_end, ref))
        b0 = np.cross(tan_end, n0)
        phi0 = rng.uniform(0, 2 * math.pi)
        for j in range(n_side):
            frac = 0.40 + 0.48 * (j + 0.5) / n_side
            idx_f = np.clip(frac, 0, 1) * (len(seg_pts) - 1)
            i0 = int(min(len(seg_pts) - 2, max(0, math.floor(idx_f))))
            u_l = idx_f - i0
            p_base = seg_pts[i0] * (1 - u_l) + seg_pts[i0 + 1] * u_l
            sw_base = float(seg_sw[i0] * (1 - u_l) + seg_sw[i0 + 1] * u_l)
            ph_base = float(seg_ph[i0] * (1 - u_l) + seg_ph[i0 + 1] * u_l)
            seg_tan = normalize(seg_pts[i0 + 1] - seg_pts[i0])
            phi = phi0 + j * 2.39996 + rng.uniform(-0.3, 0.3)
            radial = math.cos(phi) * n0 + math.sin(phi) * b0
            alpha = math.radians(rng.uniform(34, 58))
            dir0 = normalize(seg_tan * math.cos(alpha) + radial * math.sin(alpha) + np.array([0, 0, 0.14]))
            L = rng.uniform(0.19, 0.30) * (1.10 - 0.28 * frac)
            bpts = np.array([
                p_base,
                p_base + dir0 * (L * 0.5) + np.array([0, 0, 0.024]),
                p_base + dir0 * L + np.array([0, 0, -0.008]),
            ])
            if bpts[-1, 2] < skirt_floor_z(float(bpts[-1, 0]), float(bpts[-1, 1])) - 0.04:
                continue
            bsw = np.clip([sw_base, sw_base + 0.04, sw_base + 0.08], 0.0, 1.0)
            bph = np.array([ph_base, ph_base, ph_base])
            tv, tf, tuv, tcol = tube_arrays_wind(bpts, [0.0032, 0.0022, 0.0014], bsw, bph, sides=3, cap=False)
            bark_v.append(tv)
            bark_f.append(tf + vcnt)
            bark_uv.append(tuv)
            bark_col.append(tcol)
            vcnt += len(tv)
            shoots.append((bpts, bsw, bph, 0.0018, False))

    attach_pts, y_dirs, z_dirs, full_scales, site_sway, site_phase = [], [], [], [], [], []
    for pts, sws, phs, twig_r, skip_vault in shoots:
        seg_lens = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        arc = np.concatenate([[0.0], np.cumsum(seg_lens)])
        total_len = max(arc[-1], 1e-4)
        n_here = max(4, int(round(total_len / spacing)))
        phi0 = rng.uniform(0, 2 * math.pi)
        tan_all = normalize(np.gradient(pts, axis=0))
        for k in range(n_here):
            u = (k + 0.5) / n_here
            if skip_vault and u < 0.32:
                continue
            s = u * total_len
            idx = int(np.clip(np.searchsorted(arc, s) - 1, 0, len(pts) - 2))
            frac = (s - arc[idx]) / max(seg_lens[idx], 1e-6)
            p = pts[idx] * (1 - frac) + pts[idx + 1] * frac
            floor_z = skirt_floor_z(p[0], p[1])
            if not skip_vault and (p[2] < floor_z - 0.04 or (p[2] < floor_z + 0.08 and rng.uniform(0, 1) < 0.25)):
                continue
            T = normalize(tan_all[idx] * (1 - frac) + tan_all[idx + 1] * frac)
            ref = np.array([1.0, 0.0, 0.0]) if abs(T[0]) < 0.85 else np.array([0.0, 1.0, 0.0])
            n_p = normalize(np.cross(T, ref))
            b_p = np.cross(T, n_p)
            phi = phi0 + k * 2.39996323 + rng.uniform(-0.20, 0.20)
            radial = math.cos(phi) * n_p + math.sin(phi) * b_p

            attach = p + radial * (twig_r * 0.85)
            pitch = math.radians(rng.uniform(34, 54))
            y_dir = normalize(T * math.cos(pitch) + radial * math.sin(pitch) + np.array([0.0, 0.0, 0.12]))
            up_ref = normalize(np.array([0.0, 0.0, 1.0]) + radial * 0.36 + np.array([0.0, 0.0, -0.06]) + rng.normal(0, 0.22, size=3))
            x_dir = normalize(np.cross(y_dir, up_ref))
            z_dir = normalize(np.cross(x_dir, y_dir))
            roll = rng.normal(0.0, 0.34)
            z_rolled = z_dir * math.cos(roll) + x_dir * math.sin(roll)

            scale = rng.uniform(0.175, 0.235) * (1.12 - 0.24 * u)
            attach_pts.append(attach)
            y_dirs.append(y_dir)
            z_dirs.append(z_rolled)
            full_scales.append(scale)
            site_sway.append(float(sws[idx] * (1 - frac) + sws[idx + 1] * frac))
            site_phase.append(float(phs[idx] * (1 - frac) + phs[idx + 1] * frac))

    Y = np.array(y_dirs)
    Z = np.array(z_dirs)
    X = normalize(np.cross(Y, Z))
    Z = normalize(np.cross(X, Y))
    n_sites = len(full_scales)
    rng_u = np.random.default_rng(777)
    arch = dict(
        bark_v=np.vstack(bark_v),
        bark_f=np.vstack(bark_f),
        bark_uv=np.vstack(bark_uv),
        bark_col=np.vstack(bark_col),
        attach=np.array(attach_pts),
        lx=X, ly=Y, lz=Z,
        full_scale=np.array(full_scales),
        sway=np.array(site_sway),
        phase=np.array(site_phase),
        leaf_phase=rng_u.random(n_sites),
    )
    print(f"[Architecture] {time.time() - t0:.2f}s bark_tris={len(arch['bark_f']):,} leaf_sites={n_sites:,}", flush=True)
    return arch


def make_wood_material(alb_img, n_img, r_img):
    mat = bpy.data.materials.new(name="Bark")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")

    alb_tex = nt.nodes.new("ShaderNodeTexImage")
    alb_tex.image = alb_img
    nt.links.new(alb_tex.outputs["Color"], bsdf.inputs["Base Color"])

    norm_tex = nt.nodes.new("ShaderNodeTexImage")
    norm_tex.image = n_img
    norm_map = nt.nodes.new("ShaderNodeNormalMap")
    norm_map.inputs["Strength"].default_value = 0.85
    nt.links.new(norm_tex.outputs["Color"], norm_map.inputs["Color"])
    nt.links.new(norm_map.outputs["Normal"], bsdf.inputs["Normal"])

    rough_tex = nt.nodes.new("ShaderNodeTexImage")
    rough_tex.image = r_img
    nt.links.new(rough_tex.outputs["Color"], bsdf.inputs["Roughness"])
    mat.use_backface_culling = False
    return mat


def make_leaf_material(alb_img, n_img, r_img):
    mat = bpy.data.materials.new(name="Leaf")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.45
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.08

    alb_tex = nt.nodes.new("ShaderNodeTexImage")
    alb_tex.image = alb_img
    nt.links.new(alb_tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(alb_tex.outputs["Alpha"], bsdf.inputs["Alpha"])

    norm_tex = nt.nodes.new("ShaderNodeTexImage")
    norm_tex.image = n_img
    norm_map = nt.nodes.new("ShaderNodeNormalMap")
    norm_map.inputs["Strength"].default_value = 0.65
    nt.links.new(norm_tex.outputs["Color"], norm_map.inputs["Color"])
    nt.links.new(norm_map.outputs["Normal"], bsdf.inputs["Normal"])

    rough_tex = nt.nodes.new("ShaderNodeTexImage")
    rough_tex.image = r_img
    nt.links.new(rough_tex.outputs["Color"], bsdf.inputs["Roughness"])

    mat.blend_method = "CLIP"
    mat.alpha_threshold = 0.42
    mat.use_backface_culling = False
    return mat


def build_canopy(arch, lf_v, lf_f, lf_uv, leaf_mat):
    """Build all candidate twig leaf sites with individual 128x128 lifecycle UVs."""
    bases = arch["attach"]
    scales = arch["full_scale"]
    lx, ly, lz = arch["lx"], arch["ly"], arch["lz"]
    m = len(bases)
    nv = len(lf_v)

    tx = lf_v[None, :, 0] * scales[:, None]
    ty = (lf_v[None, :, 1] + 0.5) * scales[:, None]
    tz = lf_v[None, :, 2] * scales[:, None]
    pos = (
        bases[:, None, :]
        + tx[:, :, None] * lx[:, None, :]
        + ty[:, :, None] * ly[:, None, :]
        + tz[:, :, None] * lz[:, None, :]
    ).reshape(-1, 3)

    faces = (lf_f[None, :, :] + (np.arange(m, dtype=np.int32) * nv)[:, None, None]).reshape(-1, 3)
    uv0 = np.tile(lf_uv, (m, 1))

    ids = np.arange(m, dtype=np.int32)
    tx_idx = (ids % SHED_TEX_SIZE + 0.5) / SHED_TEX_SIZE
    ty_idx = (ids // SHED_TEX_SIZE + 0.5) / SHED_TEX_SIZE
    uv1 = np.repeat(np.column_stack([tx_idx, ty_idx]), nv, axis=0).astype(np.float32)

    r_tr = np.repeat(trunk_sway_at_z(bases[:, 2]), nv)
    g_br = np.repeat(arch["sway"], nv)
    b_ph = np.repeat(arch["phase"], nv)
    a_lf = np.repeat(arch["leaf_phase"], nv)
    cols = np.column_stack([r_tr, g_br, b_ph, a_lf]).astype(np.float32)

    b = WindMeshBuilder()
    b.add(pos, faces, uv0, cols, v_uv1=uv1)
    return b.build("Canopy", leaf_mat), m


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for col in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for block in list(col):
            if block.users == 0:
                col.remove(block)


def main():
    clear_scene()
    nodes, parents, radii, child_count, node_sway, node_phase = grow_skeleton()
    arch = build_architecture(nodes, parents, radii, child_count, node_sway, node_phase)
    lf_v, lf_f, lf_uv = leaf_template()

    bark_alb, bark_n, bark_r = build_wood_textures()
    leaf_alb, leaf_n, leaf_r = build_leaf_textures()

    bark_mat = make_wood_material(bark_alb, bark_n, bark_r)
    leaf_mat = make_leaf_material(leaf_alb, leaf_n, leaf_r)

    bb = WindMeshBuilder()
    bb.add(arch["bark_v"], arch["bark_f"], arch["bark_uv"], arch["bark_col"])
    bark_obj = bb.build("Bark", bark_mat)
    canopy_obj, leaf_count = build_canopy(arch, lf_v, lf_f, lf_uv, leaf_mat)

    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "tree.blend"))

    bpy.ops.object.select_all(action="DESELECT")
    bark_obj.select_set(True)
    canopy_obj.select_set(True)
    bpy.context.view_layer.objects.active = bark_obj

    glb_path = os.path.join(OUT_DIR, "tree.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_cameras=False,
        export_lights=False,
        export_apply=False,
        export_materials="EXPORT",
        export_texcoords=True,
        export_vertex_color="ACTIVE",
        export_attributes=True,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=7,
        export_draco_position_quantization=12,
        export_draco_normal_quantization=9,
        export_draco_texcoord_quantization=12,
        export_draco_color_quantization=10,
    )
    print(f"Exported tree.glb ({leaf_count:,} leaves, {os.path.getsize(glb_path) / 1024:.1f} KiB)", flush=True)


if __name__ == "__main__":
    main()
