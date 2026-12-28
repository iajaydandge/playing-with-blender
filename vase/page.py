"""Generate a self-contained full-viewport index.html for the ceramic vase model.

Run with:
    uv run python vase/page.py
"""

import base64
from pathlib import Path

HERE = Path(__file__).resolve().parent


def data_uri(name):
    encoded = base64.b64encode((HERE / name).read_bytes()).decode("ascii")
    return f"data:model/gltf-binary;base64,{encoded}"


TEMPLATE = r"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Ceramic Vase - Blender Model</title>
    <link rel="icon" href="../favicon.ico" />
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link
      href="https://fonts.googleapis.com/css2?family=Cardo:wght@400;700&display=swap"
      rel="stylesheet"
    />
    <script
      type="module"
      src="https://unpkg.com/@google/model-viewer@4.1.0/dist/model-viewer.min.js"
    ></script>
    <style>
      :root {
        --bg: #181a1f;
        --panel-2: rgba(46, 50, 58, 0.85);
        --text: #ece9e2;
        --viewer-glow: radial-gradient(circle at 50% 48%, rgba(235, 232, 225, 0.04) 0%, rgba(235, 232, 225, 0) 68%);
      }
      html[data-theme="light"] {
        --bg: #eceae4;
        --panel-2: rgba(244, 242, 236, 0.90);
        --text: #22252a;
        --viewer-glow: radial-gradient(circle at 50% 48%, rgba(244, 242, 236, 0.7) 0%, rgba(236, 234, 228, 0) 70%);
      }
      * { box-sizing: border-box; }
      html, body {
        margin: 0;
        height: 100%;
        overflow: hidden;
        background: var(--bg);
        color: var(--text);
        font-family: "Cardo", Georgia, serif;
        -webkit-font-smoothing: antialiased;
        transition: background 0.25s ease, color 0.25s ease;
      }
      model-viewer {
        position: fixed;
        inset: 0;
        width: 100vw;
        height: 100dvh;
        background: var(--viewer-glow);
        outline: none;
        border: none;
        --progress-bar-height: 0px;
      }
      model-viewer:focus,
      model-viewer:focus-visible {
        outline: none;
      }
      model-viewer::part(default-progress-bar) {
        display: none;
      }
      .hud-top {
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        z-index: 10;
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: clamp(1.1rem, 3vw, 2rem) clamp(1.25rem, 3.5vw, 2.5rem);
        pointer-events: none;
      }
      .nav-pill,
      .theme-toggle {
        pointer-events: auto;
        appearance: none;
        cursor: pointer;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 0.45rem 0.95rem;
        border: none;
        border-radius: 999px;
        background: var(--panel-2);
        backdrop-filter: blur(10px);
        color: var(--text);
        font-family: inherit;
        font-size: 0.88rem;
        font-weight: 700;
        letter-spacing: 0.01em;
        text-decoration: none;
        transition: opacity 0.2s ease;
      }
      .nav-pill:hover,
      .theme-toggle:hover { opacity: 0.88; }
    </style>
  </head>
  <body>
    <model-viewer
      id="viewer"
      src="__MODEL__"
      alt="Interactive 3D ceramic vase with flowers"
      camera-controls
      auto-rotate
      camera-orbit="32.57deg 77.25deg auto"
      camera-target="0.15m 1.55m 0m"
      field-of-view="30deg"
      shadow-intensity="1"
      environment-image="neutral"
      interaction-prompt="auto"
    ></model-viewer>

    <header class="hud-top">
      <a class="nav-pill" href="../index.html" aria-label="Back to home">Back</a>
      <button
        type="button"
        class="theme-toggle"
        id="theme-toggle"
        aria-label="Switch to light mode"
        title="Switch to light mode"
        aria-pressed="false"
      ></button>
    </header>

    <script>
      const viewer = document.getElementById("viewer");
      const themeBtn = document.getElementById("theme-toggle");
      function applyTheme(mode) {
        const isLight = mode === "light";
        const label = isLight ? "Switch to dark mode" : "Switch to light mode";
        document.documentElement.dataset.theme = mode;
        themeBtn.textContent = isLight ? "Dark" : "Light";
        themeBtn.setAttribute("aria-label", label);
        themeBtn.setAttribute("title", label);
        themeBtn.setAttribute("aria-pressed", isLight ? "true" : "false");
        viewer.exposure = isLight ? 1.15 : 1.0;
        viewer.shadowIntensity = isLight ? 0.85 : 1.0;
      }
      themeBtn.addEventListener("click", () => {
        const next = document.documentElement.dataset.theme === "light" ? "dark" : "light";
        applyTheme(next);
        try { localStorage.setItem("vase-theme", next); } catch (_) {}
      });
      try {
        const saved = localStorage.getItem("vase-theme");
        applyTheme(saved === "light" ? "light" : "dark");
      } catch (_) {
        applyTheme("dark");
      }
    </script>
  </body>
</html>
"""


def main():
    html = TEMPLATE.replace("__MODEL__", data_uri("vase.glb"))
    assert "__MODEL__" not in html
    out = HERE / "index.html"
    out.write_text(html, encoding="utf-8")
    print(f"Wrote {out} ({out.stat().st_size / 1024:.1f} KiB)")


if __name__ == "__main__":
    main()
