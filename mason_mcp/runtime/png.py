"""Offscreen 3Dmol.js rendering using a private, short-lived browser profile."""

from __future__ import annotations

import base64
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageChops
from scipy.spatial.transform import Rotation


def _browser() -> str:
    override = os.environ.get("MASON_BROWSER")
    if override:
        exe = shutil.which(override)
        if not exe:
            raise RuntimeError("MASON_BROWSER must point to an executable Chrome, Edge or Chromium browser.")
        return exe
    paths = []
    if sys.platform == "darwin":
        for folder in (Path("/Applications"), Path.home() / "Applications"):
            for name in ("Google Chrome", "Microsoft Edge", "Chromium"):
                paths.append(folder / f"{name}.app/Contents/MacOS/{name}")
    elif sys.platform == "win32":
        for key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            if os.environ.get(key):
                paths.extend(Path(os.environ[key]) / name for name in
                             ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe"))
    for name in [*paths, "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                 "microsoft-edge", "microsoft-edge-stable", "chrome-headless-shell"]:
        exe = shutil.which(str(name))
        if exe:
            return exe
    raise RuntimeError("PNG export requires Chrome, Edge or Chromium. Set MASON_BROWSER to its "
                       "executable, or use fmt='html' and select Settings > Save PNG in the viewer.")


def _positions(structure, rotation, repeat):
    if len(repeat) != 3 or any(int(n) != n or n < 1 for n in repeat):
        raise ValueError("repeat must contain three positive integers")
    # Preserve the original Cartesian axes and the ordering of successive rotations.
    coords = np.asarray(structure.cart_coords)
    offsets = np.indices(repeat).reshape(3, -1).T @ structure.lattice.matrix
    coords = (coords[None, :, :] + offsets[:, None, :]).reshape(-1, 3)
    for part in rotation.split(",") if rotation.strip() else ():
        part = part.strip()
        if not re.fullmatch(r"[+-]?(?:\d+\.?\d*|\.\d+)[xyz]", part):
            raise ValueError("Use comma-separated rotations in degrees, e.g. -30z,-86x")
        coords = Rotation.from_euler(part[-1], float(part[:-1]), degrees=True).apply(coords)
    coords -= (coords.min(axis=0) + coords.max(axis=0)) / 2
    symbols = [s.specie.symbol for s in structure] * len(offsets)
    return [[el, *xyz] for el, xyz in zip(symbols, coords.tolist())]


_PAGE = """<!doctype html><meta charset="utf-8">
<script src="3Dmol-min.js"></script>
<div id="view" style="position:relative;width:3200px;height:1920px"></div>
<script>
const data = DATA_JSON;
const viewer = $3Dmol.createViewer("view", {backgroundColor:"white"});
const model = viewer.addModel();
model.addAtoms(data.atoms.map(([elem,x,y,z]) => ({elem,x,y,z,bonds:[],bondOrder:[]})));
STYLE_JS
styleModel(data.tolerance);
viewer.setProjection("orthographic");
viewer.zoomTo();
const view = viewer.getView();
view.splice(0, 3, 0, 0, 0);
viewer.setView(view);
viewer.setSlab(-data.depth, data.depth);
viewer.render();
// Measure the actual projection in pixels per angstrom before fitting the atom bounds.
const [a,b] = viewer.modelToScreen([{x:0,y:0,z:0},{x:1,y:0,z:0}]);
const px = Math.hypot(a.x-b.x,a.y-b.y);
viewer.zoom(Math.min(3200/data.width,1920/data.height)*0.95/px);
viewer.render();
document.body.textContent = viewer.pngURI();
</script>"""


def export(structure, path, rotation, repeat, tolerance, style):
    if not 1.0 <= tolerance <= 1.6:
        raise ValueError("bond_tolerance must be between 1.0 and 1.6")
    atoms = _positions(structure, rotation, repeat)
    browser = _browser()
    span = np.ptp(np.array([row[1:] for row in atoms]), axis=0)
    params = dict(atoms=atoms, width=span[0]+2.2, height=span[1]+2.2,
                  depth=max(80., span[2]+10), tolerance=tolerance)
    page = _PAGE.replace("STYLE_JS", style).replace("DATA_JSON", json.dumps(params, allow_nan=False))
    with tempfile.TemporaryDirectory(prefix="mason-png-") as tmp:
        root = Path(tmp).resolve()
        shutil.copyfile(Path(__file__).resolve().parents[1]/"assets"/"3Dmol-min.js", root/"3Dmol-min.js")
        scene = root / "scene.html"
        scene.write_text(page, encoding="utf-8")
        cmd = [browser, "--headless", "--no-first-run", "--no-default-browser-check",
               "--disable-background-networking", "--disable-extensions", "--disable-sync",
               "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--force-device-scale-factor=1",
               f"--user-data-dir={root / 'profile'}", "--dump-dom", scene.as_uri()]
        try:
            result = subprocess.run(cmd, capture_output=True, timeout=45, check=False)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("3Dmol.js PNG export timed out after 45 seconds.") from exc
        match = re.search(rb"<body[^>]*>data:image/png;base64,([A-Za-z0-9+/=]+)", result.stdout)
        if result.returncode or not match:
            raise RuntimeError("3Dmol.js could not render the image. Check browser WebGL support "
                               "and sandbox permissions, or open the HTML viewer and select Save PNG.")
        image = Image.open(io.BytesIO(base64.b64decode(match[1]))).convert("RGB")
    if not ImageChops.difference(image, Image.new("RGB", image.size, "white")).getbbox():
        raise RuntimeError("3Dmol.js produced an empty image. Check browser WebGL support.")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.resize((1600, 960), Image.Resampling.LANCZOS).save(path, format="PNG")
    return path
