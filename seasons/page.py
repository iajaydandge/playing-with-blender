"""Generate a self-contained full-viewport index.html for the six tree seasons.

Embeds the six Draco-compressed GLBs as base64 data URIs so double-clicking index.html
from disk (file://) works, while only one model is active in the viewer.

Run with:
    uv run python seasons/page.py
"""

import base64
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDER = ["vasant", "grishma", "varsha", "sharad", "hemant", "shishir"]
DEFAULT = "varsha"


def data_uri(name):
    encoded = base64.b64encode((HERE / name).read_bytes()).decode("ascii")
    return f"data:model/gltf-binary;base64,{encoded}"


TEMPLATE = r"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Six Seasons of a Tree - Ritu Chakra</title>
    <link rel="icon" href="../favicon.ico" />
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link
      href="https://fonts.googleapis.com/css2?family=Cardo:wght@400;700&family=Yatra+One&display=swap"
      rel="stylesheet"
    />
    <script
      type="module"
      src="https://unpkg.com/@google/model-viewer@4.1.0/dist/model-viewer.min.js"
    ></script>
    <style>
      :root {
        --bg-base: #17191d;
        --bg: color-mix(in srgb, var(--bg-base) 95%, var(--accent));
        --panel: rgba(31, 34, 40, 0.55);
        --panel-2: rgba(46, 50, 58, 0.85);
        --text: #ece9e2;
        --muted: #9da2ab;
        --accent: #4ca64e;
        --eyebrow-color: var(--accent);
        --viewer-glow: radial-gradient(circle at 50% 48%, rgba(235, 232, 225, 0.04) 0%, rgba(235, 232, 225, 0) 68%);
      }
      html[data-theme="light"] {
        --bg-base: #eceae4;
        --bg: color-mix(in srgb, var(--bg-base) 95%, var(--accent));
        --panel: rgba(226, 223, 215, 0.55);
        --panel-2: rgba(244, 242, 236, 0.90);
        --text: #22252a;
        --muted: #5c616a;
        --eyebrow-color: color-mix(in srgb, var(--accent) 68%, #22252a);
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
        letter-spacing: 0;
        -webkit-font-smoothing: antialiased;
        transition: background 0.25s ease, color 0.25s ease;
      }
      .mr {
        font-family: "Yatra One", serif;
        font-weight: 400;
        letter-spacing: 0;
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
      .theme-toggle:hover {
        opacity: 0.88;
      }

      .hud-bottom {
        position: fixed;
        left: 50%;
        bottom: clamp(1rem, 3vw, 1.85rem);
        transform: translateX(-50%);
        width: min(94vw, 900px);
        z-index: 10;
        pointer-events: none;
      }
      .tabs {
        display: flex;
        flex-wrap: wrap;
        justify-content: center;
        gap: 0.45rem;
        pointer-events: auto;
      }
      .tab {
        appearance: none;
        cursor: pointer;
        text-align: center;
        padding: 0.55rem 0.95rem;
        border: none;
        border-radius: 999px;
        background: transparent;
        color: var(--muted);
        font-family: inherit;
        transition: color 0.2s ease, background 0.2s ease;
      }
      .tab:hover {
        color: var(--text);
        background: var(--panel);
      }
      .tab.active {
        color: var(--text);
        background: var(--panel-2);
        backdrop-filter: blur(10px);
      }
      .tab .name {
        display: inline-flex;
        align-items: baseline;
        font-size: 0.96rem;
        font-weight: 700;
        letter-spacing: 0;
        line-height: 1.3;
        white-space: nowrap;
      }
      .tab.active .name { font-weight: 700; }
      .tab .name .mr { font-size: 1.06em; line-height: 1; }
      .tab .name .sep { margin: 0 0.22em; opacity: 0.55; }
      .tab .name .en { font-weight: inherit; color: inherit; }
    </style>
  </head>
  <body>
    <model-viewer
      id="viewer"
      data-season="__DEFAULT_KEY__"
      src="__DEFAULT_MODEL__"
      alt="Interactive 3D seasonal tree"
      camera-controls
      autoplay
      camera-orbit="__CAMERA_ORBIT__"
      camera-target="__CAMERA_TARGET__"
      field-of-view="__FIELD_OF_VIEW__"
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

    <nav class="hud-bottom" aria-label="Choose a season">
      <div class="tabs" id="tabs" role="group"></div>
    </nav>

    <script>
      const ORDER = __ORDER_JSON__;
      const INFO = __INFO_JSON__;
      const MODELS = __MODELS_JSON__;
      const DEFAULT_KEY = "__DEFAULT_KEY__";

      const viewer = document.getElementById("viewer");
      const tabsEl = document.getElementById("tabs");

      function titleMarkup(d) {
        return `<span class="mr">${d.marathi}</span><span class="sep">/</span><span class="en">${d.english}</span>`;
      }

      ORDER.forEach((key) => {
        const d = INFO[key];
        const label = d.marathi + "/" + d.english;

        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "tab";
        btn.dataset.key = key;
        btn.setAttribute("aria-label", label);
        btn.innerHTML = '<span class="name">' + titleMarkup(d) + "</span>";
        btn.addEventListener("click", () => selectSeason(key));
        tabsEl.appendChild(btn);
      });

      function selectSeason(key) {
        const d = INFO[key];
        document.documentElement.style.setProperty("--accent", d.accent);

        if (viewer.getAttribute("data-season") !== key) {
          viewer.setAttribute("data-season", key);
          viewer.src = MODELS[key];
        }

        document.querySelectorAll(".tab").forEach((el) => {
          const active = el.dataset.key === key;
          el.classList.toggle("active", active);
          el.setAttribute("aria-pressed", active ? "true" : "false");
        });
      }

      viewer.addEventListener("load", () => {
        if (viewer.paused) viewer.play();
      });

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
        try { localStorage.setItem("ritu-theme", next); } catch (_) {}
      });
      try {
        const saved = localStorage.getItem("ritu-theme");
        applyTheme(saved === "light" ? "light" : "dark");
      } catch (_) {
        applyTheme("dark");
      }

      selectSeason(DEFAULT_KEY);
    </script>
  </body>
</html>
"""


SEASONS = {
    "vasant":  {"marathi": "\u0935\u0938\u0902\u0924",     "english": "Spring",  "accent": "#a9de56"},
    "grishma": {"marathi": "\u0917\u094d\u0930\u0940\u0937\u094d\u092e", "english": "Summer",  "accent": "#8fd162"},
    "varsha":  {"marathi": "\u0935\u0930\u094d\u0937\u093e",   "english": "Monsoon", "accent": "#68ba59"},
    "sharad":  {"marathi": "\u0936\u0930\u0926",             "english": "Autumn",  "accent": "#9aa843"},
    "hemant":  {"marathi": "\u0939\u0947\u092e\u0902\u0924", "english": "Fall",    "accent": "#f7c852"},
    "shishir": {"marathi": "\u0936\u093f\u0936\u093f\u0930", "english": "Winter",  "accent": "#9a683b"},
}

CAMERA_ORBIT = "34.38deg 65.74deg 11.001m"
CAMERA_TARGET = "0m 2.335m 0m"
FIELD_OF_VIEW = "30.22deg"


def main():
    info = {key: dict(SEASONS[key]) for key in ORDER}
    models = {key: data_uri(f"{key}/{key}.glb") for key in ORDER}

    html = (
        TEMPLATE
        .replace("__DEFAULT_MODEL__", models[DEFAULT])
        .replace("__CAMERA_ORBIT__", CAMERA_ORBIT)
        .replace("__CAMERA_TARGET__", CAMERA_TARGET)
        .replace("__FIELD_OF_VIEW__", FIELD_OF_VIEW)
        .replace("__ORDER_JSON__", json.dumps(ORDER))
        .replace("__INFO_JSON__", json.dumps(info))
        .replace("__MODELS_JSON__", json.dumps(models))
        .replace("__DEFAULT_KEY__", DEFAULT)
    )
    for bad in ("__DEFAULT_", "__CAMERA_", "__FIELD_", "__ORDER_", "__INFO_", "__MODELS_"):
        assert bad not in html, f"Unreplaced placeholder {bad}"
    for banned in ("months-pill", 'class="months"', '"months"', '"period"', "pre-winter", "prewinter", "lit."):
        assert banned not in html, f"Banned string found in HTML: {banned}"

    out = HERE / "index.html"
    out.write_text(html, encoding="utf-8")
    print(f"Wrote {out} ({out.stat().st_size / 1024 / 1024:.2f} MiB)")


if __name__ == "__main__":
    main()
