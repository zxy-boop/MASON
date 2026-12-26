"""Offline PNG and viewer regression tests."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageChops
from pymatgen.core import Structure, Lattice

from mason_mcp.runtime import png, render


class Rendering(unittest.TestCase):
    def setUp(self):
        self.s = Structure(Lattice.cubic(12), ["C", "O"], [[0,0,0], [0,0,1.15]],
                           coords_are_cartesian=True)

    def test_display_only(self):
        before = self.s.cart_coords.copy()
        atoms = png._positions(self.s, "-90x,90z", (2,1,1))
        self.assertEqual(len(atoms), 4)
        xyz = np.array([row[1:] for row in atoms])
        np.testing.assert_allclose(xyz[1]-xyz[0], [-1.15,0,0], atol=1e-9)
        np.testing.assert_allclose(xyz[2]-xyz[0], [0,12,0], atol=1e-9)
        np.testing.assert_allclose(self.s.cart_coords, before)
        with self.assertRaises(ValueError):
            png._positions(self.s, "bad", (1,1,1))

    def test_missing_browser(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"MASON_BROWSER": tmp+"/absent"}):
            out = Path(tmp)/"old.png"
            out.write_bytes(b"original")
            with self.assertRaisesRegex(RuntimeError, "MASON_BROWSER"):
                render.render_png(self.s, out)
            self.assertEqual(out.read_bytes(), b"original")
            html = render.render_html(self.s, Path(tmp)/"test.html").read_text(encoding="utf8")
            self.assertIn("Save PNG", html)
            self.assertIn(render._STYLE, html)

    def test_real_png(self):
        try:
            png._browser()
        except RuntimeError:
            if os.environ.get("MASON_REQUIRE_PNG"):
                raise
            self.skipTest("No browser installed")
        with tempfile.TemporaryDirectory() as tmp:
            out = render.render_png(self.s, Path(tmp)/"test space.png", rotation="-90x")
            with Image.open(out) as im:
                self.assertEqual(im.size, (1600, 960))
                self.assertEqual(im.format, "PNG")
                x,y,u,v = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
                self.assertTrue(0 < x < u < im.width and 0 < y < v < im.height)
                a = np.array(im, dtype=int)
                self.assertTrue(((a[:,:,0]-a[:,:,1]) > 80).any(), "Missing oxygen")
