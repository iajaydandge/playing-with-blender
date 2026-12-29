# Playing with Blender using AI

Procedural 3D scenes, Draco-compressed glTF (`GLB`) models, and self-contained full-viewport `<model-viewer>` web viewers built with pure Blender Python and NumPy.

Live viewers: [blender.ajaydandge.dev](https://blender.ajaydandge.dev/) (`tree/`, `seasons/`, `vase/`, `scene/`).

## Setup

- **Blender**: `5.3.1` (`CYCLES` on `CPU`, OpenImageDenoise; no GPU required)
- **Python tooling**: `uv` (`uv run python tree/page.py`, `seasons/page.py`, `vase/page.py`, `scene/page.py`); Blender uses its own bundled Python + NumPy for scene scripts

## Folder Structure & Naming Convention

- Single lowercase word or kebab-case filenames organized by project and season:
  - `index.html`: root GitHub Pages landing page linking to `tree/`, `seasons/`, `vase/`, and `scene/`
  - `tree/`: live Three.js wind-reactive tree (`tree/index.html`, `tree/page.py`, `tree/tree.py`, `tree/tree.blend`, `tree/tree.glb`)
  - `seasons/`: seasonal branching tree (`seasons/index.html`, `seasons/page.py`, `seasons/seasons.py`, `seasons/seasons.blend`, plus `seasons/<season>/<season>.glb`)
  - `vase/`: ceramic vase still life (`vase/index.html`, `vase/page.py`, `vase/vase.py`, `vase/vase.blend`, `vase/vase-dark.blend`, `vase/vase.glb`)
  - `scene/`: studio sphere/pedestal still life (`scene/index.html`, `scene/page.py`, `scene/scene.py`, `scene/scene.blend`, `scene/scene.glb`)

## File Inventory

### Scripts & Metadata

| Path | Purpose |
|---|---|
| `scene/scene.py` | Builds the simple studio still life (sphere on a beveled pedestal with accent shapes). Saves `scene/scene.blend` and exports `scene/scene.glb` (pass `-- --render` for PNG). |
| `scene/page.py` | Generates the full-viewport `scene/index.html` embedding `scene/scene.glb` as a base64 data URI with a `Light`/`Dark` toggle. |
| `vase/vase.py` | Builds the ceramic vase still life. Saves `vase/vase.blend` and exports `vase/vase.glb`. Accepts `--dark` for `vase/vase-dark.blend` and `--render` for optional PNG. |
| `vase/page.py` | Generates the full-viewport `vase/index.html` embedding `vase/vase.glb` as a base64 data URI with a `Light`/`Dark` toggle. |
| `tree/tree.py` | Builds the autonomous living Three.js tree mesh with procedural outer-bark plates, serrated veined leaves, sturdy single trunk + side branch, continuous fork wind weights (`COLOR_0`), and per-leaf GPU UVs (`TEXCOORD_1`). Saves `tree/tree.blend` and exports `tree/tree.glb`. |
| `tree/page.py` | Generates the full-viewport Three.js `tree/index.html` with wind-reactive leaves, continuous layered grass, dark soil pockets, stones, Web Audio wind/leaf/bird soundscape (`Sound - On`/`Off`), and `Light`/`Dark` toggle. |
| `seasons/seasons.py` | Grows one shared Space Colonization Algorithm (SCA) branching skeleton in pure NumPy and builds a high-poly 3D-leafed tree across six Hindu-calendar seasons (Ritus). Saves `seasons/seasons.blend` for `varsha` and exports six Draco-compressed GLBs (`seasons/<season>/<season>.glb`) with 5 s looping falling-leaf animations. Flags: `-- --seasons vasant,varsha`, `-- --season varsha`, `-- --render`. |
| `seasons/page.py` | Generates the full-viewport `seasons/index.html` with `Yatra One` (Marathi script) and `Cardo` (English serif) typography, `Light`/`Dark` pill toggle, borderless `<model-viewer>`, and all six season GLBs embedded as base64 data URIs. Works directly from disk (`file://`). |

### Interactive Web Models (glTF 2.0 Binary)

Season GLBs (`183,748`-`279,196` triangles) are **Draco-compressed** (`493.0`-`771.0 KiB` each). All contain one 5.0-second looping animation clip named `Scene` driving that season's falling leaves (`export_animation_mode="SCENE"`, `export_anim_scene_split_object=False`), and all share identical `Bark` geometry (`170,260` triangles).

| Path | Size on disk | Triangles | Canopy leaves | Clip `Scene` channels | Details |
|---|---|---|---|---|---|
| `seasons/vasant/vasant.glb` | 532.4 KiB (545,184 B) | 216,208 | 3,795 | 48 (16 leaves) | Vasanta (Spring): small tender lime-green baby leaves on outer shoot tips with pink-bronze new flushes. |
| `seasons/grishma/grishma.glb` | 664.4 KiB (680,360 B) | 255,364 | 7,048 | 54 (18 leaves) | Grishma (Summer): leaves expanding toward full size in fresh medium green. |
| `seasons/varsha/varsha.glb` | 742.5 KiB (760,300 B) | 279,196 | 9,036 | 54 (18 leaves) | Varsha (Monsoon, default): peak mature glossy emerald/jade canopy with 100% leaf retention and 18 drifting green leaves. |
| `seasons/sharad/sharad.glb` | 771.0 KiB (789,472 B) | 269,632 | 8,143 | 84 (28 leaves) | Sharada (Autumn): mature leaves turning marigold and gold with lingering olive-green pockets. |
| `seasons/hemant/hemant.glb` | 720.2 KiB (737,476 B) | 228,100 | 4,518 | 126 (42 leaves) | Hemanta (Fall): peak amber, burnt-orange, rust, and gold color with heavy leaf fall and litter. |
| `seasons/shishir/shishir.glb` | 493.0 KiB (504,800 B) | 183,748 | 678 | 78 (26 leaves) | Shishira (Winter): mostly bare fine branch skeleton with scattered dry ochre/russet leaves and dense litter below. |
| `tree/tree.glb` | 2.92 MiB (3,062,396 B) | - | 15,007 | GPU lifecycle | Wind-reactive broadleaf tree with packed procedural bark and leaf textures for the live Three.js lifecycle viewer. |
| `vase/vase.glb` | 439.3 KiB (449,868 B) | - | - | none (static) | Ceramic vase still life: hollow revolved vase, wooden coaster, 3 curved bezier stems, 2 stylized flowers, bud, 4 leaves, 2 beveled blocks. |
| `scene/scene.glb` | 177.2 KiB (181,456 B) | - | - | none (static) | Simple sphere and beveled pedestal still life. |

All GLBs exclude the studio cyclorama, lights, and camera so only the modeled subjects ship (`use_selection=True`).

### Editable Blender Scenes & Demo Pages

| Path | Size on disk | Details |
|---|---|---|
| `tree/tree.blend` | 12.25 MiB (12,840,806 B) | Editable Three.js wind-tree Blender scene with procedural wood/leaf textures. |
| `seasons/seasons.blend` | 6.93 MiB (7,264,344 B) | Editable scene for the default `varsha` stage (`DEFAULT_SEASON = "varsha"`), including animation keyframes, cyclorama, lights, and camera. |
| `vase/vase.blend` | 197.6 KiB (202,343 B) | Editable light-theme vase scene. |
| `vase/vase-dark.blend` | 197.4 KiB (202,091 B) | Editable dark-theme vase scene. |
| `scene/scene.blend` | 205.7 KiB (210,643 B) | Editable simple still-life scene. |
| `tree/index.html` | 3.96 MiB (4,147,296 B) | Full-viewport interactive Three.js viewer embedding `tree/tree.glb` with autonomous breeze, leaf lifecycle, uneven grass/soil/pebbles ground, audio, `Back` link, and `Light`/`Dark` toggle. |
| `seasons/index.html` | 6.08 MiB (6,380,087 B) | Full-viewport interactive viewer embedding all six Draco GLBs as base64 data URIs. Features borderless `<model-viewer>`, top-left `Back` link, top-right `Light`/`Dark` pill toggle with soft off-white/gray palettes, and 6 borderless `Marathi/English` season tabs (`Vasanta/Spring` through `Shishira/Winter`). |
| `vase/index.html` | 590.5 KiB (604,708 B) | Full-viewport interactive viewer embedding `vase/vase.glb` with `Back` link and `Light`/`Dark` toggle. |
| `scene/index.html` | 241.0 KiB (246,821 B) | Full-viewport interactive viewer embedding `scene/scene.glb` with `Back` link and `Light`/`Dark` toggle. |

## What Was Built

### 1. Simple Studio Still Life (`scene/scene.py` & `scene/page.py`)

Creates a smooth teal sphere on a beveled cream pedestal, a coral accent sphere, and a tilted coral torus on a dark floor, exported to `scene/scene.glb` and embedded into `scene/index.html`.

### 2. Ceramic Vase Still Life (`vase/vase.py` & `vase/page.py`)

- **Hollow vase** made with a custom lathe/revolve helper over 21 radius-height profile points with consistent normals and smooth shading
- **Rounded walnut coaster**, **three bezier curve stems**, **stylized flowers** oriented with an explicit orthonormal tangent basis, **four sage leaves**, and **two beveled stacked blocks**
- Exported to `vase/vase.glb` and embedded into `vase/index.html`

### 3. Realistic High-Poly Seasonal Tree (`seasons/seasons.py` & `seasons/page.py`)

Models one continuous leaf life cycle across the six Ritus on a single shared branching skeleton (zero sphere/icosphere foliage cores, zero ground plate, zero rain threads, zero puddles):

- **Shared SCA branching skeleton (`12.95 s` once per run)**:
  - Space Colonization Algorithm (`seed=42`, `9,200` attractors, `step=0.07`, `influence=0.74`, `kill=0.172`) guided by 10 invisible mathematical sampling envelopes (`LOBE_SPECS` -- sampling volumes only, never instantiated as meshes).
  - Converged in `53` iterations to `4,367` skeleton nodes, `688` terminal tips, max height `Zmax = 4.57 m`, trunk base radius `r0 = 0.215 m`, with pipe-model tapering (`alpha = 2.55`).
  - Heavy-path chain decomposition follows the thickest child continuously from root to tip and anchors every secondary branch directly inside its parent node (`[p, i, ...]`), eliminating fork air gaps and stub caps (`170,260` bark triangles, `6` root buttresses anchored cleanly at `z = 0`, `1,826` shoots).
- **Twig-attached 3D leaves (`9,036` candidate leaf sites)**:
  - Golden-angle phyllotaxis (`2.39996323 rad` / ~`137.5 deg`) along shoots, with a vaulted underside filter (no leaf sites below `Z = 1.90 m`; 55% thinned in `1.90-2.10 m`) so the trunk and scaffold limbs stay clearly visible.
  - Each leaf is an `11`-vertex, `12`-triangle curved V-folded lance-ovate blade whose petiole base sits directly on a twig (`0.14-0.22 m` mature length, scaled per season by `len_f` and `wid_f`, and tilted downward by `droop` in drier/later stages).
- **One leaf life cycle across six Ritus**:

| Key | Season | Stage | Retain | Scale (`len_f x wid_f`) | Canopy leaves | Mean length | Litter | Falling leaves |
|---|---|---|---|---|---|---|---|---|
| `vasant` | `Vasanta/Spring` | New baby leaves | 42% | `0.68 x 0.86` | 3,795 | 0.1148 m | 18 | 16 |
| `grishma` | `Grishma/Summer` | Leaves growing | 78% | `0.88 x 0.92` | 7,048 | 0.1564 m | 26 | 18 |
| `varsha` | `Varsha/Monsoon` | Full green canopy | 100% | `1.00 x 1.00` | 9,036 | 0.1781 m | 24 | 18 |
| `sharad` | `Sharada/Autumn` | Turning gold | 90% | `1.00 x 1.00` | 8,143 | 0.1780 m | 110 | 28 |
| `hemant` | `Hemanta/Fall` | Amber fall | 50% | `0.96 x 0.96` | 4,518 | 0.1722 m | 260 | 42 |
| `shishir` | `Shishira/Winter` | Mostly bare | 7.5% | `0.88 x 0.90` | 678 | 0.1634 m | 420 | 26 |

- **Litter & looping particles**: realistic fallen leaves (`0.12-0.17 m`) resting on `z = 0`, and seamless 5.0 s (`120` frames at `24 fps`) falling-leaf animations using integer `2*pi` spin terms, zero-scale wrap key pairs, and matched frame 0/120 poses.
- **Canonical fixed camera**: fitted once on the full `varsha` tree (`loc = (5.6636, -8.2776, 6.8547)`, `target = (0, 0, 2.3347)`, 50 mm lens, `fov = 30.22 deg`), mirrored into `<model-viewer>` via `camera-orbit="34.38deg 65.74deg 11.001m"`, `camera-target="0m 2.335m 0m"`, `field-of-view="30.22deg"`.
- **Full-viewport viewer (`seasons/index.html`)**: embeds all six Draco GLBs as base64 data URIs for offline `file://` playback, uses `Yatra One` for Marathi and bold `Cardo` (`700`) for English with borderless `Marathi/English` tabs, and includes a `Light`/`Dark` pill toggle (`localStorage`-backed) with soft off-white and charcoal-gray palettes tinted gently by the active season. Each season GLB is pre-shaded in Blender (`seasons/seasons.py`).

### 4. Interactive Wind Tree (`tree/tree.py` & `tree/page.py`)

Autonomous Three.js viewer embedding `tree/tree.glb` with procedural outer-bark and veined leaf textures, live per-leaf lifecycle shader, light breeze and falling-leaf swirl physics, layered grass with soil pockets and stones, Web Audio wind/leaf/bird soundscape, and cursor breeze interaction.

## How to Regenerate

Run from the repository root:

```powershell
# Wind Tree GLB + tree/tree.blend
blender --background --python tree/tree.py
uv run python tree/page.py

# Seasons GLBs + seasons/seasons.blend (varsha) (pass -- --render for PNGs)
blender --background --python seasons/seasons.py
uv run python seasons/page.py

# Ceramic vase and studio scene
blender --background --python vase/vase.py
uv run python vase/page.py

blender --background --python scene/scene.py
uv run python scene/page.py
```

To preview over HTTP:

```powershell
uv run python -m http.server 8765
```

Then open `http://127.0.0.1:8765/tree/`, `http://127.0.0.1:8765/seasons/`, `http://127.0.0.1:8765/vase/`, or `http://127.0.0.1:8765/scene/`.
