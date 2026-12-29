"""High-poly realistic branching tree following one leaf life cycle across six Ritus.

One shared space-colonization branching skeleton (trunk -> scaffold limbs -> branches
-> twigs) is grown once in pure NumPy and reused unchanged for all six seasons. Only
leaf retention, leaf size, leaf orientation, leaf palette, fallen-leaf litter, and
falling-leaf particles change from stage to stage. There are zero sphere/ellipsoid
foliage cores and zero rain or puddle meshes: every leaf is a V-folded 3D blade whose
petiole base sits on a real twig.

Leaf life cycle:
  vasant  (Vasanta)  -> new baby leaves on outer shoot tips (small scale)
  grishma (Grishma)  -> leaves growing toward full size (medium scale)
  varsha  (Varsha)   -> peak mature glossy green canopy (full scale)
  sharad  (Sharada)  -> mature leaves turning gold / marigold
  hemant  (Hemanta)  -> amber/rust color peak and heavy leaf fall
  shishir (Shishira) -> mostly bare branches, few dry clinging leaves

Outputs per season in seasons/:
  - <season>/<season>.glb  high-poly GLB (Draco) with one looping 5 s clip named "Scene"
  - <season>/<season>.png  optional 960x720 Cycles CPU render (pass -- --render)
  - seasons.blend          editable scene for DEFAULT_SEASON (varsha)

Run with:
    blender --background --python seasons/seasons.py
    blender --background --python seasons/seasons.py -- --season varsha
"""

import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

OUT_DIR = os.path.dirname(os.path.abspath(__file__))

FPS = 24
FRAME_START = 0
FRAME_END = 120
PERIOD_FRAMES = 120
DEFAULT_SEASON = "varsha"

SEASON_ORDER = ["vasant", "grishma", "varsha", "sharad", "hemant", "shishir"]

# Invisible mathematical sampling envelopes ONLY (guide where space-colonization
# attractor points are sampled; never instantiated as meshes of any kind).
# (center xyz, radii xyz, sampling weight)
LOBE_SPECS = [
    ((0.00, 0.00, 2.42), (1.15, 1.10, 1.02), 1.05),    # central leader lobe above trunk tip
    ((0.00, 0.00, 3.12), (1.32, 1.22, 0.90), 1.10),    # inner-mid fill
    ((0.05, 0.05, 3.86), (1.45, 1.30, 0.74), 1.30),    # broad top dome
    ((-1.30, -0.35, 2.95), (1.10, 1.00, 0.78), 1.10),  # left upper-mid
    ((1.34, -0.25, 2.98), (1.10, 1.00, 0.78), 1.10),   # right upper-mid
    ((-1.62, -0.30, 2.56), (0.92, 0.90, 0.58), 0.78),  # lower-left spreading limb (lifted)
    ((1.65, -0.22, 2.58), (0.92, 0.90, 0.58), 0.78),   # lower-right spreading limb (lifted)
    ((0.05, -1.12, 2.98), (1.10, 0.92, 0.74), 0.85),   # front-mid
    ((-0.82, 0.92, 3.12), (1.05, 0.96, 0.80), 0.90),   # back-left
    ((0.88, 0.90, 3.15), (1.05, 0.96, 0.80), 0.90),    # back-right
]

# Season styling: palettes are 5 leaf tones only (no core/interior blob materials).
# retention = fraction of leaf sites kept; len_f / wid_f scale mature leaf length/width;
# droop tilts leaf midribs downward in drier stages.
SEASONS = {
    "vasant": {
        "title": "Vasanta",
        "marathi": "\u0935\u0938\u0902\u0924",
        "subtitle": "New baby leaves",
        "description": (
            "Bud break on bare twigs: small, tender lime-green baby leaves unfurl along "
            "the outer shoot tips with a few pink-bronze new flushes, while the inner "
            "branch structure stays clearly visible."
        ),
        "mode": "spring",
        "retain": 0.42,
        "len_f": 0.68,
        "wid_f": 0.86,
        "droop": 0.0,
        "leaf_roughness": 0.54,
        "leaf_coat": 0.05,
        "leaf_palette": ["#c8ec74", "#a9de56", "#8ac947", "#e0f49a", "#e6a487"],
        "backdrop": "#efe9e0",
        "ground": "#9fb884",
        "ground_roughness": 0.88,
        "bark": "#7c6653",
        "bark_roughness": 0.88,
        "key_color": (1.0, 0.96, 0.90),
        "litter_count": 18,
        "particle_type": "leaves",
        "particle_count": 16,
        "particle_cycles": 1,
    },
    "grishma": {
        "title": "Grishma",
        "marathi": "\u0917\u094d\u0930\u0940\u0937\u094d\u092e",
        "subtitle": "Leaves growing",
        "description": (
            "The baby leaves expand toward full size in warm light. Fresh medium-green "
            "foliage fills out the branching crown while young twigs and the inner "
            "branch network still show through."
        ),
        "mode": "grow",
        "retain": 0.78,
        "len_f": 0.88,
        "wid_f": 0.92,
        "droop": 0.0,
        "leaf_roughness": 0.48,
        "leaf_coat": 0.08,
        "leaf_palette": ["#6fbf52", "#8fd162", "#4fa23e", "#397f32", "#a7bc52"],
        "backdrop": "#ece6d8",
        "ground": "#9aa86b",
        "ground_roughness": 0.90,
        "bark": "#7c6653",
        "bark_roughness": 0.88,
        "key_color": (1.0, 0.94, 0.86),
        "litter_count": 26,
        "particle_type": "leaves",
        "particle_count": 18,
        "particle_cycles": 1,
    },
    "varsha": {
        "title": "Varsha",
        "marathi": "\u0935\u0930\u094d\u0937\u093e",
        "subtitle": "Full green canopy",
        "description": (
            "Peak leaf growth: a dense, glossy emerald and jade canopy on real twigs "
            "with natural sky gaps and a clean open trunk below. Mature green leaves "
            "glisten in soft light and a few green leaves drift down on the breeze."
        ),
        "mode": "full",
        "retain": 1.00,
        "len_f": 1.00,
        "wid_f": 1.00,
        "droop": 0.0,
        "leaf_roughness": 0.35,
        "leaf_coat": 0.38,
        "leaf_palette": ["#4ca64e", "#68ba59", "#32853f", "#247033", "#7ec462"],
        "backdrop": "#dde5df",
        "ground": "#789a62",
        "ground_roughness": 0.86,
        "bark": "#6f5b4b",
        "bark_roughness": 0.82,
        "key_color": (0.95, 0.99, 0.97),
        "litter_count": 24,
        "particle_type": "leaves",
        "particle_count": 18,
        "particle_cycles": 1,
    },
    "sharad": {
        "title": "Sharada",
        "marathi": "\u0936\u0930\u0926",
        "subtitle": "Turning gold",
        "description": (
            "Mature leaves begin to turn. Marigold and clear gold spread across the "
            "outer crown while pockets of olive-green linger, and the first yellowing "
            "leaves settle on the moss below."
        ),
        "mode": "gold",
        "retain": 0.90,
        "len_f": 1.00,
        "wid_f": 1.00,
        "droop": -0.03,
        "leaf_roughness": 0.56,
        "leaf_coat": 0.05,
        "leaf_palette": ["#b7bd4c", "#9aa843", "#f2cf55", "#e8b337", "#d4952c"],
        "backdrop": "#f0e7d2",
        "ground": "#a5a468",
        "ground_roughness": 0.90,
        "bark": "#7c6653",
        "bark_roughness": 0.88,
        "key_color": (1.0, 0.95, 0.88),
        "litter_count": 110,
        "particle_type": "leaves",
        "particle_count": 28,
        "particle_cycles": 1,
    },
    "hemant": {
        "title": "Hemanta",
        "marathi": "\u0939\u0947\u092e\u0902\u0924",
        "subtitle": "Amber fall",
        "description": (
            "Peak color change and heavy leaf fall. Half the crown has let go, exposing "
            "warm amber, burnt-orange, rust, and gold sprays among bare branches, with "
            "thick leaf litter under the tree."
        ),
        "mode": "autumn",
        "retain": 0.50,
        "len_f": 0.96,
        "wid_f": 0.96,
        "droop": -0.14,
        "leaf_roughness": 0.58,
        "leaf_coat": 0.04,
        "leaf_palette": ["#f0a232", "#f7c852", "#e46b28", "#b8401e", "#c99a3a"],
        "backdrop": "#efe0cd",
        "ground": "#a89a64",
        "ground_roughness": 0.90,
        "bark": "#7c6653",
        "bark_roughness": 0.88,
        "key_color": (1.0, 0.94, 0.86),
        "litter_count": 260,
        "particle_type": "leaves",
        "particle_count": 42,
        "particle_cycles": 1,
    },
    "shishir": {
        "title": "Shishira",
        "marathi": "\u0936\u093f\u0936\u093f\u0930",
        "subtitle": "Mostly bare",
        "description": (
            "Late-cycle rest: nearly all leaves have fallen. Fine bare branches and "
            "twigs trace the full crown skeleton, with only a few dry curled ochre and "
            "russet leaves clinging on and deep leaf litter below."
        ),
        "mode": "winter",
        "retain": 0.075,
        "len_f": 0.88,
        "wid_f": 0.90,
        "droop": -0.30,
        "leaf_roughness": 0.62,
        "leaf_coat": 0.0,
        "leaf_palette": ["#b5834c", "#9a683b", "#caa26a", "#7f5532", "#b59b62"],
        "backdrop": "#e9e5dd",
        "ground": "#94906d",
        "ground_roughness": 0.90,
        "bark": "#7c6653",
        "bark_roughness": 0.88,
        "key_color": (1.0, 0.95, 0.88),
        "litter_count": 420,
        "particle_type": "leaves",
        "particle_count": 26,
        "particle_cycles": 1,
    },
}

DISC_RADIUS = 2.75
DISC_Y_SCALE = 0.92
DISC_TOP_Z = 0.07
DISC_BEVEL = 0.03


# ---------------------------------------------------------------------------
# Math, color, and mesh helpers
# ---------------------------------------------------------------------------

def hex_to_linear(hex_color):
    h = hex_color.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in srgb]
    return tuple(lin)


def normalize(v, axis=-1):
    n = np.linalg.norm(v, axis=axis, keepdims=True)
    return v / np.maximum(n, 1e-12)


def smoothstep01(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def catmull_rom_chain(points, radii, subdiv):
    pts = np.asarray(points, dtype=np.float64)
    rad = np.asarray(radii, dtype=np.float64)
    if len(pts) == 1:
        return np.vstack([pts[0], pts[0] + np.array([0.0, 0.0, 0.02])]), np.array([rad[0], rad[0]])
    keep = [0]
    for i in range(1, len(pts)):
        if np.linalg.norm(pts[i] - pts[keep[-1]]) > 5e-4:
            keep.append(i)
    pts, rad = pts[keep], rad[keep]
    if len(pts) == 1:
        return np.vstack([pts[0], pts[0] + np.array([0.0, 0.0, 0.02])]), np.array([rad[0], rad[0]])
    if len(pts) == 2:
        ts = np.linspace(0, 1, max(2, subdiv + 1))[:, None]
        return (1 - ts) * pts[0] + ts * pts[1], (1 - ts[:, 0]) * rad[0] + ts[:, 0] * rad[1]
    ext_p = np.vstack([pts[0] * 2 - pts[1], pts, pts[-1] * 2 - pts[-2]])
    ext_r = np.concatenate([[rad[0] * 2 - rad[1]], rad, [rad[-1] * 2 - rad[-2]]])
    out_p, out_r = [], []
    last = len(ext_p) - 3
    for i in range(1, len(ext_p) - 2):
        ts = np.linspace(0, 1, subdiv, endpoint=(i == last))
        t2, t3 = ts * ts, ts * ts * ts
        p0, p1, p2, p3 = ext_p[i - 1], ext_p[i], ext_p[i + 1], ext_p[i + 2]
        q0, q1, q2, q3 = ext_r[i - 1], ext_r[i], ext_r[i + 1], ext_r[i + 2]
        out_p.append(0.5 * ((2 * p1) + (-p0 + p2) * ts[:, None] + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2[:, None] + (-p0 + 3 * p1 - 3 * p2 + p3) * t3[:, None]))
        out_r.append(0.5 * ((2 * q1) + (-q0 + q2) * ts + (2 * q0 - 5 * q1 + 4 * q2 - q3) * t2 + (-q0 + 3 * q1 - 3 * q2 + q3) * t3))
    sp, sr = np.vstack(out_p), np.concatenate(out_r)
    d = np.linalg.norm(np.diff(sp, axis=0), axis=1)
    good = np.concatenate([[True], d > 4e-4])
    if good.sum() < 2:
        return np.vstack([pts[0], pts[-1] + np.array([0, 0, 0.005])]), np.array([rad[0], rad[-1]])
    return sp[good], np.maximum(sr[good], 0.0014)


def tube_arrays(pts, rads, sides, flare=False, cap=True, furrow=False):
    """Tapered triangle-mesh tube along pts with parallel-transport frames."""
    pts = np.asarray(pts, dtype=np.float64)
    rads = np.asarray(rads, dtype=np.float64)
    keep = [0]
    for i in range(1, len(pts)):
        if np.linalg.norm(pts[i] - pts[keep[-1]]) > 6e-4:
            keep.append(i)
    pts, rads = pts[keep], rads[keep]
    n = len(pts)
    if n < 2:
        pts = np.vstack([pts[0], pts[0] + np.array([0.0, 0.0, 0.012])])
        rads = np.array([rads[0], rads[0]])
        n = 2
    tang = np.zeros_like(pts)
    tang[0] = pts[1] - pts[0]
    tang[-1] = pts[-1] - pts[-2]
    if n > 2:
        tang[1:-1] = pts[2:] - pts[:-2]
    tang = normalize(tang)
    verts = []
    ang = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    n_prev = None
    for i in range(n):
        t = tang[i]
        if n_prev is None:
            ref = np.array([0.0, 0.0, 1.0]) if abs(t[2]) < 0.92 else np.array([1.0, 0.0, 0.0])
            n_prev = normalize(np.cross(t, ref))
        else:
            n_prev = normalize(n_prev - np.dot(n_prev, t) * t)
        b = np.cross(t, n_prev)
        rr = np.full(sides, max(0.0013, float(rads[i])))
        if furrow:
            z = max(0.0, float(pts[i, 2]))
            fw = max(0.0, 1.0 - z / 1.7)
            rr = rr * (1.0 + 0.04 * fw * np.sin(7 * ang + 0.6))
        if flare:
            z = max(0.0, float(pts[i, 2]))
            w = max(0.0, (0.68 - z) / 0.68) ** 1.7
            lobe = np.maximum(0.0, np.cos(5 * ang + 0.4)) ** 2
            rr = rr * (1.0 + 0.85 * w * lobe + 0.24 * w)
        ring = pts[i][None, :] + rr[:, None] * (np.cos(ang)[:, None] * n_prev + np.sin(ang)[:, None] * b)
        verts.append(ring)
    verts = np.vstack(verts)
    jj = np.arange(n - 1, dtype=np.int32)[:, None]
    ss = np.arange(sides, dtype=np.int32)[None, :]
    sn = (ss + 1) % sides
    a = jj * sides + ss
    b2 = jj * sides + sn
    c = (jj + 1) * sides + sn
    d = (jj + 1) * sides + ss
    faces = [np.stack([a, b2, c], axis=-1).reshape(-1, 3), np.stack([a, c, d], axis=-1).reshape(-1, 3)]
    if cap:
        cs = np.arange(1, sides - 1, dtype=np.int32)
        bot = np.stack([np.zeros_like(cs), cs + 1, cs], axis=-1)
        top0 = (n - 1) * sides
        top = np.stack([np.full_like(cs, top0), top0 + cs, top0 + cs + 1], axis=-1)
        faces += [bot, top]
    return verts, np.vstack(faces)


def leaf_template():
    """Slender lance-ovate V-folded 3D leaf: 11 verts, 12 tris, length 1.0 along Y."""
    raw = [
        (0.0, -0.50, 0.0),
        (-0.115, -0.25, 0.016), (0.0, -0.25, 0.040), (0.115, -0.25, 0.016),
        (-0.175, 0.03, 0.020), (0.0, 0.03, 0.052), (0.175, 0.03, 0.020),
        (-0.105, 0.29, 0.012), (0.0, 0.29, 0.034), (0.105, 0.29, 0.012),
        (0.0, 0.50, -0.016),
    ]
    tris = np.array([
        (0, 2, 1), (0, 3, 2),
        (1, 2, 5), (1, 5, 4),
        (2, 3, 6), (2, 6, 5),
        (4, 5, 8), (4, 8, 7),
        (5, 6, 9), (5, 9, 8),
        (7, 8, 10), (8, 9, 10),
    ], dtype=np.int32)
    return np.array(raw, dtype=np.float64), tris


class MeshBuilder:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.mat_indices = []
        self.smooth = []
        self.vcount = 0

    def add(self, verts, faces, mat_index=0, smooth=True):
        verts = np.asarray(verts, dtype=np.float64)
        if isinstance(faces, np.ndarray) and faces.ndim == 2:
            sizes = np.full(faces.shape[0], faces.shape[1], dtype=np.int32)
            flat = faces.astype(np.int32).ravel() + self.vcount
            npoly = faces.shape[0]
        else:
            sizes = np.array([len(f) for f in faces], dtype=np.int32)
            flat = np.concatenate([np.asarray(f, dtype=np.int32).ravel() for f in faces]) + self.vcount
            npoly = len(sizes)
        self.verts.append(verts)
        self.faces.append((flat, sizes))
        mi = np.broadcast_to(np.asarray(mat_index, dtype=np.int32), (npoly,)).astype(np.int32)
        self.mat_indices.append(mi.copy())
        self.smooth.append(np.full(npoly, smooth, dtype=bool))
        self.vcount += len(verts)

    def build(self, name, materials):
        all_verts = np.vstack(self.verts)
        flat_indices = np.concatenate([f[0] for f in self.faces])
        totals = np.concatenate([f[1] for f in self.faces])
        starts = np.zeros(len(totals), dtype=np.int32)
        starts[1:] = np.cumsum(totals[:-1], dtype=np.int32)
        mat_idx = np.concatenate(self.mat_indices)
        smooth = np.concatenate(self.smooth)

        mesh = bpy.data.meshes.new(name)
        mesh.vertices.add(len(all_verts))
        mesh.vertices.foreach_set("co", all_verts.astype(np.float32).ravel())
        mesh.loops.add(len(flat_indices))
        mesh.loops.foreach_set("vertex_index", flat_indices)
        mesh.polygons.add(len(totals))
        mesh.polygons.foreach_set("loop_start", starts)
        mesh.polygons.foreach_set("loop_total", totals)
        mesh.polygons.foreach_set("material_index", mat_idx)
        mesh.polygons.foreach_set("use_smooth", smooth)
        for mat in materials:
            mesh.materials.append(mat)
        # CRITICAL on Blender 5.x: update() BEFORE validate(). Before update(), a
        # foreach_set mesh has 0 edges; validate() first would rebuild edges and drop faces.
        mesh.update()
        before = len(mesh.polygons)
        changed = mesh.validate(verbose=False, clean_customdata=False)
        if changed or len(mesh.polygons) != before:
            print(f"WARNING: mesh.validate changed {name} (polys {before} -> {len(mesh.polygons)})", flush=True)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj


# ---------------------------------------------------------------------------
# Shared skeleton (space colonization) and architecture
# ---------------------------------------------------------------------------

def grow_skeleton(seed=42, n_attract=9200, step=0.07, influence=0.74, kill=0.172, max_iter=140):
    """Classic space-colonization tree skeleton: attractors only, no forced tip marching."""
    t0 = time.time()
    rng = np.random.default_rng(seed)
    trunk_z = np.arange(0.0, 1.401, step)
    trunk_pts = np.column_stack([
        0.045 * np.sin(trunk_z * 1.7) - 0.015 * trunk_z,
        0.03 * np.sin(trunk_z * 2.1 + 0.5),
        trunk_z,
    ])
    nodes = list(map(tuple, trunk_pts))
    parents = [-1] + list(range(len(trunk_pts) - 1))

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
        if p[2] < 1.42:
            continue
        if p[2] < 1.66 and math.hypot(p[0], p[1]) < 0.28:
            continue
        dens = 0.66 + 0.34 * math.sin(2.2 * p[0] + 0.8) * math.cos(2.1 * p[1] - 0.5) * math.sin(2.0 * p[2] + 0.3)
        if rng.uniform(0, 1) < max(0.10, min(1.0, dens)):
            attract.append(tuple(p))
    attract = np.array(attract, dtype=np.float64)
    alive = np.ones(len(attract), dtype=bool)
    up = np.array([0.0, 0.0, 1.0])

    it_done = 0
    for it in range(max_iter):
        it_done = it + 1
        alive_idx = np.where(alive)[0]
        if len(alive_idx) == 0:
            break
        P = np.array(nodes, dtype=np.float64)
        A = attract[alive_idx]
        best_node = np.full(len(A), -1, dtype=np.int32)
        best_d2 = np.full(len(A), influence * influence, dtype=np.float64)
        for s in range(0, len(P), 800):
            P_chunk = P[s:s + 800]
            d2 = np.sum((A[:, None, :] - P_chunk[None, :, :]) ** 2, axis=2)
            mn = d2.min(axis=1)
            arg = d2.argmin(axis=1)
            closer = mn < best_d2
            best_d2[closer] = mn[closer]
            best_node[closer] = s + arg[closer]
        chosen = best_node >= 0
        if not np.any(chosen):
            print(f"Space colonization stalled at iter {it}, alive={int(alive.sum())}", flush=True)
            break
        sel_nodes, inv = np.unique(best_node[chosen], return_inverse=True)
        uvec = normalize(A[chosen] - P[sel_nodes][inv])
        dir_sum = np.zeros((len(sel_nodes), 3))
        np.add.at(dir_sum, inv, uvec)
        mean_p = P[sel_nodes]
        radial_h = normalize(np.column_stack([mean_p[:, 0], mean_p[:, 1], np.zeros(len(sel_nodes))]))
        h_fac = np.clip((2.9 - mean_p[:, 2]) / 1.4, 0.0, 1.0)[:, None]
        dir_sum = dir_sum + up[None, :] * (0.12 - 0.07 * h_fac) + radial_h * (0.10 * h_fac) + rng.normal(0, 0.065, size=dir_sum.shape)
        dirs = normalize(dir_sum)
        new_pts = P[sel_nodes] + step * dirs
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
    first_child = np.array([c[0] if c else -1 for c in children], dtype=np.int32)

    # Pipe model with slender alpha=2.55 taper so interior wood stays natural
    r = np.zeros(n_nodes, dtype=np.float64)
    for i in range(n_nodes - 1, -1, -1):
        if not children[i]:
            r[i] = 0.0030
        else:
            r[i] = float(np.sum(np.power(r[children[i]], 2.55))) ** (1.0 / 2.55)
    r *= (0.215 / r[0])
    for i in range(1, n_nodes):
        r[i] = max(0.0023, min(r[i], r[parents[i]] * 0.96))

    dt = time.time() - t0
    tips = int(np.sum((child_count == 0) & (nodes[:, 2] > 1.3)))
    print(
        f"[Skeleton] {dt:.2f}s iters={it_done} nodes={n_nodes} tips={tips} "
        f"r0={r[0]:.3f}m Zmax={nodes[:, 2].max():.2f}m",
        flush=True,
    )
    return nodes, parents, r, child_count, first_child, dt


def build_architecture(nodes, parents, radii, child_count, first_child, seed=99, spacing=0.044):
    """Turn skeleton into tapered tubes and phyllotactic leaf sites on fine shoots."""
    t0 = time.time()
    rng = np.random.default_rng(seed)
    all_v, all_f, vcnt = [], [], 0
    n_nodes = len(nodes)
    children = [[] for _ in range(n_nodes)]
    for i in range(1, n_nodes):
        children[parents[i]].append(i)
    for ch in children:
        if len(ch) > 1:
            ch.sort(key=lambda idx: float(radii[idx]), reverse=True)

    # Heavy-path chain decomposition: each chain follows the thickest child continuously,
    # and every secondary branch starts directly at its parent node inside the parent limb
    # so there are zero air gaps or floating stub caps at forks.
    chains = []
    for i in range(n_nodes):
        p = parents[i]
        is_heavy_child = (p >= 0) and (children[p][0] == i)
        if not is_heavy_child:
            chain = [p, i] if p >= 0 else [i]
            cur = i
            while children[cur]:
                cur = children[cur][0]
                chain.append(cur)
            chains.append(chain)

    n_term = []
    for chain in chains:
        is_root_chain = chain[0] == 0
        pts = nodes[chain]
        rads = radii[chain].copy()
        if not is_root_chain:
            # Anchor base inside parent limb without bulging past parent radius
            rads[0] = min(float(rads[0]) * 0.90, float(rads[1]) * 1.15)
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
        spts, srads = catmull_rom_chain(pts, rads, subdiv)
        is_tip_chain = child_count[chain[-1]] == 0
        if is_tip_chain and spts[-1, 2] > 1.55 and rads[-1] < 0.026:
            tan_end = normalize(spts[-1] - spts[max(0, len(spts) - 2)])
            ext = rng.uniform(0.05, 0.11)
            ext_pts = np.array([spts[-1] + tan_end * ext * u + np.array([0, 0, -0.020 * u * u]) for u in (0.5, 1.0)])
            spts = np.vstack([spts, ext_pts])
            srads = np.concatenate([srads, [srads[-1] * 0.75, 0.0020]])
        tv, tf = tube_arrays(spts, srads, sides=sides, flare=is_root_chain, cap=True, furrow=is_root_chain)
        all_v.append(tv)
        all_f.append(tf + vcnt)
        vcnt += len(tv)
        if is_tip_chain and spts[-1, 2] > 1.55 and rads[-1] < 0.026:
            n_term.append(spts)

    # Six root buttresses anchoring cleanly onto z=0
    for k in range(6):
        a = k * (2 * math.pi / 6) + rng.uniform(-0.22, 0.22)
        L = rng.uniform(0.75, 1.15)
        dir_xy = np.array([math.cos(a), math.sin(a), 0.0])
        rpts = np.array([
            dir_xy * 0.12 + np.array([0, 0, 0.16]),
            dir_xy * (L * 0.36) + np.array([0, 0, 0.065]),
            dir_xy * (L * 0.70) + np.array([0, 0, 0.024]),
            dir_xy * L + np.array([0, 0, 0.008]),
        ])
        tv, tf = tube_arrays(rpts, [0.090, 0.055, 0.028, 0.008], sides=10, cap=True)
        all_v.append(tv)
        all_f.append(tf + vcnt)
        vcnt += len(tv)

    # Terminal shoots and their lateral side twigs
    shoots = []
    for spts in n_term:
        seg_pts = [spts[-1]]
        acc = 0.0
        for k in range(len(spts) - 1, 0, -1):
            acc += float(np.linalg.norm(spts[k] - spts[k - 1]))
            seg_pts.append(spts[k - 1])
            if acc >= 0.27:
                break
        seg_pts = np.array(seg_pts[::-1])
        shoots.append((seg_pts, 0.0023))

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
            tv, tf = tube_arrays(bpts, [0.0032, 0.0022, 0.0014], sides=3, cap=False)
            all_v.append(tv)
            all_f.append(tf + vcnt)
            vcnt += len(tv)
            shoots.append((bpts, 0.0018))

    bark_v = np.vstack(all_v)
    bark_f = np.vstack(all_f)

    # Phyllotactic (golden angle 137.5 deg) leaf sites on twig surfaces, vaulting the
    # lower bole so the trunk and scaffold limbs are visible from the ground up.
    attach_pts, y_dirs, z_dirs, full_scales, shoot_u, opens, hues = [], [], [], [], [], [], []
    for pts, twig_r in shoots:
        seg_lens = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        arc = np.concatenate([[0.0], np.cumsum(seg_lens)])
        total_len = max(arc[-1], 1e-4)
        n_here = max(4, int(round(total_len / spacing)))
        phi0 = rng.uniform(0, 2 * math.pi)
        tan_all = normalize(np.gradient(pts, axis=0))
        for k in range(n_here):
            u = (k + 0.5) / n_here
            s = u * total_len
            idx = int(np.clip(np.searchsorted(arc, s) - 1, 0, len(pts) - 2))
            frac = (s - arc[idx]) / max(seg_lens[idx], 1e-6)
            p = pts[idx] * (1 - frac) + pts[idx + 1] * frac
            if p[2] < 1.90:
                continue
            if p[2] < 2.10 and rng.uniform(0, 1) < 0.55:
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

            scale = rng.uniform(0.16, 0.20) * (1.12 - 0.26 * u)
            r_horiz = math.hypot(p[0], p[1])
            openness = float(np.clip(0.38 * (p[2] - 1.9) / 2.8 + 0.42 * min(1.0, r_horiz / 2.3) + 0.20 * rng.random(), 0.0, 1.0))
            hn = math.sin(p[0] * 1.45 + 0.6) * math.cos(p[1] * 1.55 - 0.3) + 0.55 * math.sin(p[2] * 1.35 + p[0] * 0.8)

            attach_pts.append(attach)
            y_dirs.append(y_dir)
            z_dirs.append(z_rolled)
            full_scales.append(scale)
            shoot_u.append(u)
            opens.append(openness)
            hues.append(hn)

    Y = np.array(y_dirs)
    Z = np.array(z_dirs)
    X = normalize(np.cross(Y, Z))
    Z = normalize(np.cross(X, Y))
    n_sites = len(full_scales)
    arch = dict(
        bark_v=bark_v, bark_f=bark_f,
        attach=np.array(attach_pts), lx=X, ly=Y, lz=Z,
        full_scale=np.array(full_scales), shoot_u=np.array(shoot_u),
        open=np.array(opens), hue_noise=np.array(hues),
        urand=np.random.default_rng(777).random(n_sites),
    )
    # Sanity check: bark triangle index validity and zero-area count
    tri_v = bark_v[bark_f]
    areas = 0.5 * np.linalg.norm(np.cross(tri_v[:, 1] - tri_v[:, 0], tri_v[:, 2] - tri_v[:, 0]), axis=1)
    print(
        f"[Architecture] {time.time() - t0:.2f}s bark tris={len(bark_f):,} shoots={len(shoots)} "
        f"leaf sites={n_sites:,} bark zero-area tris={int((areas < 1e-10).sum())}",
        flush=True,
    )
    return arch, time.time() - t0


# ---------------------------------------------------------------------------
# Seasonal foliage placement (pure 3D leaves on real twig sites, no cores)
# ---------------------------------------------------------------------------

def season_selection(arch, cfg):
    op, su, ur = arch["open"], arch["shoot_u"], arch["urand"]
    mode, retain = cfg["mode"], cfg["retain"]
    if mode == "spring":
        score = 0.36 * su + 0.30 * op + 0.34 * ur
        return score >= np.quantile(score, 1.0 - retain)
    if mode == "grow":
        score = 0.28 * (1.0 - np.abs(su - 0.55)) + 0.24 * op + 0.48 * ur
        return score >= np.quantile(score, 1.0 - retain)
    if mode == "full":
        return np.ones(len(op), dtype=bool)
    if mode == "gold":
        return ur < retain
    # Autumn / late-cycle abscission: dispersed across crown with mild outer-upper bias
    score = 0.24 * op + 0.12 * su + 0.64 * ur
    return score <= np.quantile(score, retain)


def season_tone_indices(sel, arch, mode):
    op_s, su_s, hn_s, ur_s = arch["open"][sel], arch["shoot_u"][sel], arch["hue_noise"][sel], arch["urand"][sel]
    if mode == "spring":
        s_t = 0.55 * hn_s + 0.5 * su_s - 0.25
        tone = np.where(s_t > 0.40, 3, np.where(s_t > 0.05, 0, np.where(s_t > -0.35, 1, 2)))
        tone[ur_s < (0.16 * su_s)] = 4  # subtle pink-bronze new flush on a few young tips
    elif mode == "grow":
        s_t = 0.6 * hn_s + 0.6 * (op_s - 0.5)
        tone = np.clip(np.floor((s_t * 0.42 + 0.5) * 5), 0, 4).astype(int)
        tone = np.where(tone == 4, np.where(ur_s > 0.85, 4, 1), tone)
    elif mode == "full":
        s_t = 0.6 * hn_s + 0.95 * (op_s - 0.5)
        tone = np.clip(np.floor((s_t * 0.42 + 0.5) * 5), 0, 4).astype(int)
    elif mode == "gold":
        turn = 0.55 * op_s + 0.35 * hn_s + 0.35 * ur_s
        tone = np.where(turn > 0.75, 2, np.where(turn > 0.52, 3, np.where(turn > 0.36, 4, np.where(turn > 0.12, 0, 1))))
    elif mode == "autumn":
        s_t = 0.6 * hn_s + 0.6 * (op_s - 0.5) + (ur_s - 0.5) * 0.6
        tone = np.clip(np.floor((s_t * 0.35 + 0.5) * 5), 0, 4).astype(int)
    else:
        tone = np.clip(np.floor((0.5 + 0.38 * hn_s + (ur_s - 0.5) * 0.6) * 5), 0, 4).astype(int)
    return tone.astype(np.int32)


def build_canopy(cfg, arch, lf_v, lf_f, leaf_mats):
    sel = season_selection(arch, cfg)
    n_all = len(arch["open"])
    scales_all = arch["full_scale"] * cfg["len_f"]
    wid_all = np.full(n_all, cfg["wid_f"])

    bases = arch["attach"][sel]
    ly = arch["ly"][sel].copy()
    lz = arch["lz"][sel].copy()
    droop = cfg["droop"]
    if abs(droop) > 1e-6:
        ly = normalize(ly + np.array([0.0, 0.0, droop]))
        lz = normalize(lz - np.sum(lz * ly, axis=1, keepdims=True) * ly)
    lx = normalize(np.cross(ly, lz))
    lz = normalize(np.cross(lx, ly))
    sc = scales_all[sel]

    tx = lf_v[None, :, 0] * (sc * wid_all[sel])[:, None]
    # Template y in [-0.5, 0.5] -> shift by +0.5 so petiole base sits on the twig attach point
    ty = (lf_v[None, :, 1] + 0.5) * sc[:, None]
    tz = lf_v[None, :, 2] * sc[:, None]
    pos = (
        bases[:, None, :]
        + tx[:, :, None] * lx[:, None, :]
        + ty[:, :, None] * ly[:, None, :]
        + tz[:, :, None] * lz[:, None, :]
    ).reshape(-1, 3)

    m = int(sel.sum())
    offsets = (np.arange(m, dtype=np.int32) * len(lf_v))[:, None, None]
    faces = (lf_f[None, :, :] + offsets).reshape(-1, 3)

    # Verify zero repeated indices and zero-area triangles in placed canopy
    tv = pos[faces]
    areas = 0.5 * np.linalg.norm(np.cross(tv[:, 1] - tv[:, 0], tv[:, 2] - tv[:, 0]), axis=1)
    zero_area = int((areas < 1e-12).sum())
    if zero_area:
        print(f"WARNING: Canopy has {zero_area} zero-area triangles", flush=True)

    tone_sel = season_tone_indices(sel, arch, cfg["mode"])
    mat_ids = np.repeat(tone_sel, len(lf_f))
    b = MeshBuilder()
    b.add(pos, faces, mat_index=mat_ids, smooth=True)
    canopy_obj = b.build("Canopy", leaf_mats)
    mean_len = float(sc.mean())
    return canopy_obj, m, mean_len, zero_area


def build_bark(arch, bark_mat):
    b = MeshBuilder()
    b.add(arch["bark_v"], arch["bark_f"], mat_index=0, smooth=True)
    return b.build("Bark", [bark_mat])


def build_litter(cfg, key, leaf_mats, lf_template, rng):
    """Fallen leaves resting on the moss disc (top z=0.07) or floor (z=0)."""
    lf_v, lf_f = lf_template
    n_litter = cfg["litter_count"]
    ang = rng.uniform(0, 2 * math.pi, n_litter)
    rr = np.where(rng.random(n_litter) < 0.78, rng.uniform(0.55, 2.45, n_litter), rng.uniform(2.45, 3.15, n_litter))
    xs, ys = rr * np.cos(ang), rr * np.sin(ang) * 0.96
    zs = ground_height(xs, ys) + 0.0025 + (np.arange(n_litter) % 5) * 0.0006

    norms = normalize(rng.normal(0, 0.08, size=(n_litter, 3)) + np.array([0.0, 0.0, 1.0]))
    yaws = rng.uniform(0, 2 * math.pi, n_litter)
    grow = np.column_stack([np.cos(yaws), np.sin(yaws), rng.uniform(-0.03, 0.05, n_litter)])
    grow = normalize(grow - np.sum(grow * norms, axis=1, keepdims=True) * norms)
    side = np.cross(grow, norms)
    scales = rng.uniform(0.12, 0.17, n_litter)

    tx = lf_v[None, :, 0] * scales[:, None]
    ty = (lf_v[None, :, 1] + 0.5) * scales[:, None]
    tz = lf_v[None, :, 2] * scales[:, None]
    origins = np.column_stack([xs, ys, zs])
    pos = (
        origins[:, None, :]
        + tx[:, :, None] * side[:, None, :]
        + ty[:, :, None] * grow[:, None, :]
        + tz[:, :, None] * norms[:, None, :]
    ).reshape(-1, 3)
    faces = (lf_f[None, :, :] + (np.arange(n_litter, dtype=np.int32) * len(lf_v))[:, None, None]).reshape(-1, 3)
    mat_ids = np.repeat(rng.integers(0, 5, size=n_litter), len(lf_f))
    b = MeshBuilder()
    b.add(pos, faces, mat_index=mat_ids, smooth=True)
    return b.build("Fallen Leaves", leaf_mats)


# ---------------------------------------------------------------------------
# Materials, stage, lighting
# ---------------------------------------------------------------------------

def make_material(name, hex_color=None, roughness=0.6, metallic=0.0, coat=0.0):
    mat = bpy.data.materials.new(name=name)
    if mat.node_tree is None:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    color = hex_to_linear(hex_color) if hex_color else (0.5, 0.5, 0.5)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    mat.use_backface_culling = False
    return mat


def point_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_area_light(name, location, target, energy, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name=name, type="AREA")
    data.energy = energy
    data.size = size
    data.color = color
    light = bpy.data.objects.new(name=name, object_data=data)
    bpy.context.scene.collection.objects.link(light)
    light.location = location
    point_at(light, target)
    return light


def build_cyclorama(material):
    profile = [(-7.0, 0.0), (1.8, 0.0)]
    radius = 2.0
    for k in range(1, 25):
        t = (math.pi / 2) * k / 24
        profile.append((1.8 + radius * math.sin(t), radius - radius * math.cos(t)))
    profile.append((3.8, 8.0))
    xs = np.linspace(-11.0, 11.0, 24)
    verts = [(x, y, z) for (y, z) in profile for x in xs]
    nx = len(xs)
    faces = []
    for j in range(len(profile) - 1):
        for i in range(nx - 1):
            a = j * nx + i
            faces.append((a, a + 1, a + nx + 1, a + nx))
    b = MeshBuilder()
    b.add(np.array(verts), faces, mat_index=0, smooth=True)
    return b.build("Cyclorama", [material])


def ground_height(x, y):
    """Flat studio floor height (z=0)."""
    return np.zeros_like(np.asarray(x, dtype=np.float64))


# ---------------------------------------------------------------------------
# Particle animation: falling leaves only (5 s seamless loop, one clip "Scene")
# ---------------------------------------------------------------------------

def particle_pose(s, u, p_start, p_end, sway, base_scale, rot_seed):
    x0, y0, z0 = p_start
    x1, y1, z1 = p_end
    env = math.sin(math.pi * u)
    x = (x0 + (x1 - x0) * u) + sway[0] * math.sin(2 * math.pi * (2 * u + rot_seed[3])) * env
    y = (y0 + (y1 - y0) * u) + sway[1] * math.cos(2 * math.pi * (1.5 * u + rot_seed[3])) * env
    z = z0 + (z1 - z0) * (u ** 1.08)

    # Integer multiples of 2*pi per unit s keep orientation continuous across internal wraps
    rx = rot_seed[0] + 2 * math.pi * 1.0 * s + 0.3 * math.sin(2 * math.pi * s)
    ry = rot_seed[1] + 0.5 * math.sin(2 * math.pi * s + rot_seed[3] * 6.28)
    rz = rot_seed[2] + 0.8 * math.sin(4 * math.pi * s + rot_seed[3] * 3.1)

    fade = smoothstep01(min(1.0, u / 0.07, (1.0 - u) / 0.07))
    sc = base_scale * fade
    return (x, y, z), (rx, ry, rz), (sc, sc, sc)


def build_particles(cfg, leaf_mats, lf_template, rng):
    count = cfg["particle_count"]
    cycles = cfg["particle_cycles"]
    pv, pf = lf_template
    meshes = []
    for m in leaf_mats:
        b = MeshBuilder()
        b.add(pv, pf, mat_index=0, smooth=True)
        tmp = b.build("tmp_particle", [m])
        meshes.append(tmp.data)
        bpy.data.objects.remove(tmp, do_unlink=True)

    objs = []
    for i in range(count):
        obj = bpy.data.objects.new(f"Falling Leaf {i + 1}", meshes[i % len(meshes)])
        bpy.context.scene.collection.objects.link(obj)

        angle = rng.uniform(0, 2 * math.pi)
        r_start = rng.uniform(0.55, 2.0)
        p_start = (r_start * math.cos(angle), r_start * math.sin(angle), rng.uniform(2.5, 3.9))
        land_angle = angle + rng.uniform(-0.7, 0.7)
        r_end = rng.uniform(1.0, 2.65)
        ex, ey = r_end * math.cos(land_angle), r_end * math.sin(land_angle)
        p_end = (ex, ey, float(ground_height(ex, ey)) + 0.012)
        rot_seed = (rng.uniform(0, 6), rng.uniform(0, 6), rng.uniform(0, 6), rng.uniform(0, 1))
        base_scale = rng.uniform(0.11, 0.15) if cfg["mode"] == "spring" else rng.uniform(0.13, 0.18)
        sway = (rng.uniform(0.16, 0.34), rng.uniform(0.16, 0.34))

        phase = (i / count + rng.uniform(-0.015, 0.015)) % 1.0
        obj.rotation_mode = "XYZ"
        prev_u = None
        for f in range(FRAME_START, FRAME_END + 1):
            s = cycles * (f / PERIOD_FRAMES) + phase
            u = s % 1.0
            pos, rot, scale = particle_pose(s, u, p_start, p_end, sway, base_scale, rot_seed)
            if prev_u is not None and u < prev_u and f > FRAME_START:
                obj.scale = (0.0, 0.0, 0.0)
                obj.keyframe_insert("scale", frame=f - 1)
                scale = (0.0, 0.0, 0.0)
            obj.location = pos
            obj.rotation_euler = rot
            obj.scale = scale
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("rotation_euler", frame=f)
            obj.keyframe_insert("scale", frame=f)
            prev_u = u
        objs.append(obj)
    return objs


# ---------------------------------------------------------------------------
# Scene lifecycle, camera framing, verification raycasts, render, export
# ---------------------------------------------------------------------------

def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.actions):
        for block in list(collection):
            if block.users == 0:
                collection.remove(block)


def configure_render(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.render.resolution_x = 960
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.fps = FPS
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END

    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    if scene.world.node_tree is None:
        scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.32, 0.31, 0.30, 1.0)
    bg.inputs["Strength"].default_value = 0.5


def fit_canonical_camera(bark_v, full_canopy_pts, lens=50.0, sensor_w=36.0, res_x=960, res_y=720):
    """Fit one fixed camera on the full (Varsha) canopy + bark; shared by all seasons."""
    view_dir = normalize(np.array([5.2, -7.6, 4.15]))  # ~24.2 deg elevation, clean 3/4 view
    all_pts = np.vstack([bark_v, full_canopy_pts])

    cam_data = bpy.data.cameras.new("FitCam")
    cam_data.lens = lens
    cam = bpy.data.objects.new("FitCam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    fx = lens / sensor_w
    fy = lens / (sensor_w * res_y / res_x)

    def proj_bounds(tz, dist):
        tgt = np.array([0.0, 0.0, tz])
        loc = tgt + view_dir * dist
        cam.location = loc.tolist()
        point_at(cam, tgt.tolist())
        bpy.context.view_layer.update()
        M = np.array(cam.matrix_world.inverted())
        Pc = all_pts @ M[:3, :3].T + M[:3, 3]
        zc = -Pc[:, 2]
        px = ((Pc[:, 0] / zc) * fx + 0.5) * res_x
        py = (0.5 - (Pc[:, 1] / zc) * fy) * res_y
        return px.min(), px.max(), py.min(), py.max()

    tz, dist = 2.0, 13.3
    for _ in range(4):
        for _k in range(3):
            x0, x1, y0, y1 = proj_bounds(tz, dist)
            yc = 0.5 * (y0 + y1)
            _, _, y0b, _ = proj_bounds(tz + 0.05, dist)
            deriv = (0.5 * (y0b + y1) - yc) / 0.05
            tz -= (yc - res_y * 0.5) / deriv
        lo_d, hi_d = 7.0, 24.0
        for _b in range(22):
            md = 0.5 * (lo_d + hi_d)
            x0, x1, y0, y1 = proj_bounds(tz, md)
            if y0 < 44.0 or y1 > res_y - 44.0 or x0 < 52.0 or x1 > res_x - 52.0:
                lo_d = md
            else:
                hi_d = md
        dist = hi_d

    x0, x1, y0, y1 = proj_bounds(tz, dist)
    loc = np.array([0.0, 0.0, tz]) + view_dir * dist
    loc_t = loc.tolist()
    tgt_t = [0.0, 0.0, tz]
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_data)

    # model-viewer (glTF Y-up: Blender (x,y,z) -> glTF (x,z,-y)) orbit and target
    off_g = np.array([loc_t[0], loc_t[2] - tz, -loc_t[1]])
    r_g = float(np.linalg.norm(off_g))
    theta = math.degrees(math.atan2(off_g[0], off_g[2]))
    phi = math.degrees(math.acos(np.clip(off_g[1] / r_g, -1.0, 1.0)))
    fov_y = math.degrees(2 * math.atan((sensor_w * res_y / res_x) / (2 * lens)))
    cam_info = {
        "location": tuple(round(v, 4) for v in loc_t),
        "target": tuple(round(v, 4) for v in tgt_t),
        "lens": lens,
        "cameraOrbit": f"{theta:.2f}deg {phi:.2f}deg {r_g:.3f}m",
        "cameraTarget": "0m " + f"{tz:.3f}m 0m",
        "fieldOfView": f"{fov_y:.2f}deg",
        "pixelMargins": [round(x0, 1), round(res_x - x1, 1), round(y0, 1), round(res_y - y1, 1)],
    }
    print(
        f"[Camera] loc={cam_info['location']} target={cam_info['target']} orbit={cam_info['cameraOrbit']} "
        f"target_mv={cam_info['cameraTarget']} fov={cam_info['fieldOfView']} margins(L,R,T,B)={cam_info['pixelMargins']}",
        flush=True,
    )
    return cam_info


def measure_scene_raycasts(scene, cam):
    """Exact ground-truth raycasts (object names, not color guesses) for crown shares and trunk visibility."""
    dg = bpy.context.evaluated_depsgraph_get()
    orig = cam.matrix_world.translation.copy()
    Rm = cam.matrix_world.to_3x3()
    lens = cam.data.lens
    fx, fy = lens / 36.0, lens / 27.0

    # Find model top/bottom rows coarsely to bound crown box
    xs_hit, ys_hit = [], []
    for py in range(0, 720, 8):
        for px in range(0, 960, 8):
            u, v = (px + 0.5) / 960.0, 1.0 - (py + 0.5) / 720.0
            dcam = Vector(((u - 0.5) / fx, (v - 0.5) / fy, -1.0)).normalized()
            hit, _, _, _, obj_h, _ = scene.ray_cast(dg, orig, (Rm @ dcam).normalized())
            if hit and obj_h.name != "Cyclorama":
                xs_hit.append(px)
                ys_hit.append(py)
    x_lo, x_hi = min(xs_hit), max(xs_hit)
    y_top = min(ys_hit)

    tot = sky = leaf = bark = 0
    y_bot_crown = y_top + int((378 - 45))  # crown region above main scaffold fork zone
    for py in range(y_top + 4, y_bot_crown, 4):
        for px in range(x_lo + 4, x_hi - 3, 4):
            u, v = (px + 0.5) / 960.0, 1.0 - (py + 0.5) / 720.0
            dcam = Vector(((u - 0.5) / fx, (v - 0.5) / fy, -1.0)).normalized()
            hit, _, _, _, obj_h, _ = scene.ray_cast(dg, orig, (Rm @ dcam).normalized())
            tot += 1
            if not hit or obj_h.name == "Cyclorama":
                sky += 1
            elif obj_h.name == "Canopy":
                leaf += 1
            elif obj_h.name == "Bark":
                bark += 1

    trunk_clear = 0
    trunk_tot = 35
    for tz in np.linspace(0.10, 1.80, trunk_tot):
        tp = Vector((0.0, 0.0, float(tz)))
        dvec = tp - orig
        hit, _, _, _, obj_h, _ = scene.ray_cast(dg, orig, dvec.normalized(), distance=dvec.length - 0.23)
        if not hit or obj_h.name != "Canopy":
            trunk_clear += 1

    return {
        "crownSkyGapPct": round(100.0 * sky / max(1, tot), 1),
        "crownLeafPct": round(100.0 * leaf / max(1, tot), 1),
        "crownBarkPct": round(100.0 * bark / max(1, tot), 1),
        "trunkClearCount": trunk_clear,
        "trunkClearTotal": trunk_tot,
    }


def assemble_season(key, cfg, arch, cam_info, lf_v, lf_f):
    rng = np.random.default_rng(420 + SEASON_ORDER.index(key) * 17)
    clear_scene()
    scene = bpy.context.scene
    configure_render(scene)

    backdrop_mat = make_material("Backdrop", hex_color=cfg["backdrop"], roughness=0.92)
    bark_mat = make_material("Bark", hex_color=cfg["bark"], roughness=cfg["bark_roughness"])
    leaf_mats = [
        make_material(f"Leaf Tone {i + 1}", hex_color=h, roughness=cfg["leaf_roughness"], coat=cfg["leaf_coat"])
        for i, h in enumerate(cfg["leaf_palette"])
    ]

    build_cyclorama(backdrop_mat)
    bark_obj = build_bark(arch, bark_mat)
    canopy_obj, canopy_leaf_count, mean_leaf_len, canopy_zero_area = build_canopy(cfg, arch, lf_v, lf_f, leaf_mats)
    litter_obj = build_litter(cfg, key, leaf_mats, (lf_v, lf_f), rng)
    particle_objs = build_particles(cfg, leaf_mats, (lf_v, lf_f), rng)

    model_objects = [canopy_obj, bark_obj, litter_obj] + particle_objs

    add_area_light("Key", (-4.5, -4.2, 6.8), (0, 0, 2.5), 1150, 4.5, cfg["key_color"])
    add_area_light("Fill", (5.2, -3.0, 3.8), (0, 0, 2.5), 300, 5.0, (0.88, 0.93, 1.0))
    add_area_light("Rim", (1.5, 4.5, 6.0), (0, 0, 2.5), 700, 3.0, (1.0, 0.92, 0.80))

    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = cam_info["lens"]
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = cam_info["location"]
    point_at(cam_obj, cam_info["target"])
    scene.camera = cam_obj

    scene.frame_set(30)
    return scene, model_objects, canopy_obj, canopy_leaf_count, mean_leaf_len, canopy_zero_area


def build_season(key, arch, cam_info, do_render=True):
    t0 = time.time()
    cfg = SEASONS[key]
    lf_v, lf_f = leaf_template()
    scene, model_objects, canopy_obj, canopy_leaf_count, mean_leaf_len, canopy_zero_area = assemble_season(
        key, cfg, arch, cam_info, lf_v, lf_f
    )

    # Mesh validation check (meshes were already update()ed before validate() in MeshBuilder)
    tri_count = 0
    validate_changes = 0
    for obj in model_objects:
        mesh = obj.data
        before = len(mesh.polygons)
        if mesh.validate(verbose=False, clean_customdata=False) or len(mesh.polygons) != before:
            validate_changes += 1
        mesh.update()
        mesh.calc_loop_triangles()
        tri_count += len(mesh.loop_triangles)

    ray_stats = measure_scene_raycasts(scene, scene.camera)
    build_seconds = time.time() - t0

    blend_path = os.path.join(OUT_DIR, "seasons.blend")
    if key == DEFAULT_SEASON:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    season_dir = os.path.join(OUT_DIR, key)
    os.makedirs(season_dir, exist_ok=True)
    png_name = f"{key}/{key}.png"
    render_seconds = 0.0
    if do_render:
        scene.render.filepath = os.path.join(OUT_DIR, png_name)
        tr = time.time()
        bpy.ops.render.render(write_still=True)
        render_seconds = time.time() - tr

    # Export selected model objects only (no cyclorama, cameras, or lights)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in model_objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = canopy_obj

    glb_name = f"{key}/{key}.glb"
    glb_path = os.path.join(OUT_DIR, glb_name)
    te = time.time()
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_cameras=False,
        export_lights=False,
        export_apply=False,
        export_materials="EXPORT",
        export_animations=True,
        export_animation_mode="SCENE",
        export_anim_scene_split_object=False,
        export_frame_range=True,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=7,
        export_draco_position_quantization=12,
        export_draco_normal_quantization=9,
    )
    export_seconds = time.time() - te

    stats = {
        "title": cfg["title"],
        "marathi": cfg["marathi"],
        "subtitle": cfg["subtitle"],
        "glb": glb_name,
        "triangles": tri_count,
        "canopyLeafCount": canopy_leaf_count,
        "meanLeafLength": round(mean_leaf_len, 4),
        "particleType": cfg["particle_type"],
        "particleCount": cfg["particle_count"],
        "swatches": list(cfg["leaf_palette"]),
        "cameraOrbit": cam_info["cameraOrbit"],
        "cameraTarget": cam_info["cameraTarget"],
        "fieldOfView": cam_info["fieldOfView"],
        "crownSkyGapPct": ray_stats["crownSkyGapPct"],
        "crownLeafPct": ray_stats["crownLeafPct"],
        "crownBarkPct": ray_stats["crownBarkPct"],
        "trunkClearCount": ray_stats["trunkClearCount"],
        "trunkClearTotal": ray_stats["trunkClearTotal"],
        "canopyZeroAreaTris": canopy_zero_area,
        "validateChanges": validate_changes,
        "buildSeconds": round(build_seconds, 2),
        "renderSeconds": round(render_seconds, 2),
        "exportSeconds": round(export_seconds, 2),
        "glbBytes": os.path.getsize(glb_path),
    }
    if do_render:
        stats["png"] = png_name
    return stats


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    seasons = SEASON_ORDER[:]
    do_render = False
    i = 0
    while i < len(argv):
        if argv[i] == "--seasons" and i + 1 < len(argv):
            seasons = argv[i + 1].split(",")
            i += 2
        elif argv[i] == "--season" and i + 1 < len(argv):
            seasons = [argv[i + 1]]
            i += 2
        elif argv[i] == "--render":
            do_render = True
            i += 1
        elif argv[i] == "--no-render":
            do_render = False
            i += 1
        else:
            i += 1
    return seasons, do_render


def main():
    seasons, do_render = parse_args()
    for key in seasons:
        if key not in SEASONS:
            raise ValueError(f"Unknown season: {key}")

    # Grow ONE shared skeleton and leaf-site architecture from scratch (no cache files).
    ts = time.time()
    nodes, parents, r, cc, fc, skel_dt = grow_skeleton()
    arch, arch_dt = build_architecture(nodes, parents, r, cc, fc)
    arch_seconds = time.time() - ts
    print(f"[Shared architecture] total build {arch_seconds:.2f}s (skeleton {skel_dt:.2f}s + tubes/leaf sites {arch_dt:.2f}s)", flush=True)

    # Canonical camera fitted once on the full Varsha canopy (all seasons share it)
    lf_v, lf_f = leaf_template()
    full_pos, _, _ = place_full_envelope(arch, lf_v)
    cam_info = fit_canonical_camera(arch["bark_v"], full_pos)

    for key in seasons:
        print(f"=== Building season: {key} (render={do_render}) ===", flush=True)
        stats = build_season(key, arch, cam_info, do_render=do_render)
        print(
            f"Done {key}: {stats['triangles']:,} model tris ({stats['canopyLeafCount']:,} canopy leaves, "
            f"mean len {stats['meanLeafLength']:.3f} m), sky {stats['crownSkyGapPct']}% / leaf {stats['crownLeafPct']}% / "
            f"bark {stats['crownBarkPct']}%, trunk clear {stats['trunkClearCount']}/{stats['trunkClearTotal']}, "
            f"build {stats['buildSeconds']}s, render {stats['renderSeconds']}s, export {stats['exportSeconds']}s, "
            f"GLB {stats['glbBytes'] / 1024 / 1024:.2f} MiB",
            flush=True,
        )


def place_full_envelope(arch, lf_v):
    bases = arch["attach"]
    sc = arch["full_scale"]
    ly, lz = arch["ly"], arch["lz"]
    lx = arch["lx"]
    tx = lf_v[None, :, 0] * sc[:, None]
    ty = (lf_v[None, :, 1] + 0.5) * sc[:, None]
    tz = lf_v[None, :, 2] * sc[:, None]
    pos = (
        bases[:, None, :]
        + tx[:, :, None] * lx[:, None, :]
        + ty[:, :, None] * ly[:, None, :]
        + tz[:, :, None] * lz[:, None, :]
    ).reshape(-1, 3)
    return pos, None, None


if __name__ == "__main__":
    main()
