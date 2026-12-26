"""Local regression cases. No model, downloaded structure, or API key required."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from pymatgen.core import Structure, Lattice

os.environ.setdefault("SEED_STATIC_PORT", "0")
from mason_mcp import server
from mason_mcp.runtime import io, matdb, mpapi, ops, selector, sites, validate

EX = Path(__file__).resolve().parents[1]/"examples"


class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.si = io.load(EX/"si_bulk.vasp")
        cls.sic = Structure.from_spacegroup(216, Lattice.cubic(4.36), ["C", "Si"],
                                           [[0, 0, 0], [.25, .25, .25]])
        cls.g = io.load(EX/"graphene.vasp")

    def test_terminations(self):
        for h in (10, 40):
            faces = set()
            for term in (0, 1):
                x, r = ops.generate_slab(self.sic, [1]*3, h, termination=term,
                                         n_layers=18, fix_bottom_fraction=0)
                face = x[np.argmax(x.cart_coords[:, 2])].specie.symbol
                faces.add(face)
                self.assertEqual([face], r["original_top"])
                self.assertEqual(18, r["n_layers"])
                self.assertEqual(0, r["fixed_atoms"])
                self.assertAlmostEqual(io.normal_clearance(x), 15)
                self.assertTrue(validate.validate_geometry(x, "slab", expected_layers=18,
                                                            expected_top=face)["valid"])
                self.assertFalse(validate.validate_geometry(x, "slab", expected_top="Pt")["valid"])
            self.assertEqual(faces, {"C", "Si"})

    def test_layered(self):
        # Two separated trilayers with a weak interlayer gap.
        mos = self.g.copy()
        mos = Structure(mos.lattice, ["S", "Mo", "S", "S", "Mo", "S"],
                        [[0, 0, z/15] for z in (0, 1.5, 3, 7.5, 9, 10.5)])
        x, r = ops.generate_slab(mos, [0, 0, 1], 16, n_layers=3, layer_policy="tightest")
        self.assertAlmostEqual(np.ptp(x.cart_coords[:, 2]), 3)
        self.assertEqual(x.composition.get_el_amt_dict(), {"S": 2, "Mo": 1})

    def test_surface_vacancies(self):
        x, r = ops.generate_slab(self.sic, [1]*3, n_layers=18, fixed_bottom_layers=5,
                                 repeat=[2, 2])
        y, v = ops.make_vacancy(x, surface="top")
        self.assertEqual(len(y), 71)
        self.assertEqual(20, r["fixed_atoms"])
        self.assertEqual(np.count_nonzero(~np.array(y.site_properties["selective_dynamics"])), 60)
        self.assertEqual(len(ops._z_layers(y)[-1]), 3)
        self.assertRaises(ValueError, ops.make_vacancy, x, surface="top", element="H")
        self.assertRaises(ValueError, ops.make_vacancy, x, surface="top", index=0)

    def test_constraints(self):
        x, _ = ops.set_selective_dynamics(self.si, mode="indices", indices=[0])
        y, _ = ops.substitute_atom(x, "Ge", index=0)
        z, _ = ops.make_interstitial(y, "H")
        self.assertEqual(list(z[0].properties["selective_dynamics"]), [False]*3)
        self.assertEqual(list(z[-1].properties["selective_dynamics"]), [True]*3)
        z, _ = ops.make_stacking_fault(x, [.3, .2])
        self.assertEqual(list(z[0].properties["selective_dynamics"]), [False]*3)
        y, _ = ops.stack_structures(self.si, x, vacuum_above=12)
        self.assertEqual(list(y[len(x)].properties["selective_dynamics"]), [False]*3)

    def test_expected_layer_count(self):
        for count in (0.5, 0, -1, True):
            with self.assertRaisesRegex(ValueError, "positive integer"):
                validate.validate_geometry(self.si, expected_layers=count)

    def test_clear_constraints(self):
        fixed, _ = ops.set_selective_dynamics(self.si, mode="indices", indices=[0])
        free, report = ops.set_selective_dynamics(fixed, mode="clear")
        self.assertEqual(report["frozen_atoms"], 0)
        self.assertEqual(report["relaxing_atoms"], len(fixed))
        self.assertNotIn("selective_dynamics", free.site_properties)
        self.assertIn("selective_dynamics", fixed.site_properties)
        self.assertTrue(np.allclose(free.cart_coords, fixed.cart_coords))
        self.assertEqual(ops.set_selective_dynamics(free, mode="clear")[0], free)
        with self.assertRaisesRegex(ValueError, "clear"):
            ops.set_selective_dynamics(fixed, mode="indices", indices=[])

    def test_rotated_slab_layers(self):
        # All sites share Cartesian z. The surface normal points along -x.
        slab = Structure([[0, 0, 4], [0, 4, 0], [-24, 0, 0]], ["Si"]*3,
                         [[0, 0, .4], [0, 0, .2], [0, 0, .3]])
        check = validate.validate_geometry(slab, "slab", expected_layers=3)
        self.assertTrue(check["valid"])
        for mode, index in [("bottom_layers", 1), ("center_layers", 2)]:
            fixed, report = ops.set_selective_dynamics(slab, mode=mode, n_layers=1)
            self.assertEqual(report["n_layers_total"], check["n_layers"])
            self.assertEqual(report["frozen_atoms"], 1)
            self.assertEqual(fixed[index].properties["selective_dynamics"], [False]*3)
        capped, _ = ops.cap_slab_bottom(slab)
        self.assertEqual(len(io.slab_layers(capped)), 4)
        self.assertAlmostEqual(io.normal_clearance(slab), io.normal_clearance(capped))
        self.assertAlmostEqual(capped.frac_coords[:, 2].min(), 0)

    def test_index_errors(self):
        self.assertEqual(sites.resolve_site(self.si, "Si2"), 1)
        for v in (0, True, "#9", "O1", "Si0"):
            self.assertRaises(ValueError, sites.resolve_site, self.si, v)
        with self.assertRaisesRegex(ValueError, "#1"):
            ops.substitute_atom(self.si, "Si", index=0)
        self.assertRaises(ValueError, ops.make_vacancy, self.si, "C", 0)

    def test_input(self):
        for data in ([0, 0, 0], [0.5, 1, 1], [1, 2]):
            self.assertRaises(ValueError, ops.make_supercell, self.si, data)
            self.assertRaises(ValueError, ops.generate_slab, self.si, data)
        for opts in (dict(min_slab_size=0), dict(fix_bottom_fraction=1.1),
                     dict(fixed_bottom_layers=-1), dict(layer_policy="other"), dict(n_layers=0)):
            self.assertRaises(ValueError, ops.generate_slab, self.si, [1]*3, **opts)
        self.assertRaises(ValueError, ops.add_vacuum, self.si, -3, True)
        self.assertRaises(ValueError, validate.validate_geometry, self.si, "sllab")
        self.assertRaises(ValueError, ops.make_stacking, self.g, gap=-1)
        self.assertRaises(ValueError, ops.make_nanotube, self.g, 6, 6, vacuum=0)
        self.assertRaises(ValueError, ops.make_nanoribbon, self.g, edge="zigzag", vacuum_transverse=-1)
        self.assertRaises(ValueError, ops.make_grain_boundary, self.si, [0, 0, 0], 60)
        self.assertRaises(ValueError, ops.make_interstitial, self.si, "Xxx")
        self.assertRaises(ValueError, ops.passivate_surface, self.si, bond_length=-1)
        self.assertRaises(ValueError, ops.add_solvent, self.g, min_dist=0)

    def test_overlap(self):
        for s in (Structure(np.diag([.4, 5, 6]), ["H"], [[0, 0, 0]]),
                  Structure(Lattice.cubic(8), ["H"]*2, [[0, 0, 0], [.99, 0, 0]])):
            self.assertFalse(validate.validate_geometry(s)["valid"])
        self.assertTrue(validate.validate_geometry(self.si)["valid"])

    def test_skewed(self):
        lat = Lattice([[3, 0, 0], [9, 1, 0], [10, 0, 9]])
        self.assertAlmostEqual(ops._min_inplane_image_distance(lat), 1.)
        s = Structure(lat, ["H"], [[0, 0, 0]])
        self.assertAlmostEqual(io.normal_clearance(s), 9.)
        lat = Lattice([[4, 0, 0], [3, 2, 0], [0, 0, 12]])
        s = Structure(lat, ["Si"], [[0, 0, 0]])
        t = Structure(lat, ["Si"], [[.48, .46, 0]])
        path, data = ops.interpolate_structures(s, t, 3, 0)
        self.assertAlmostEqual(data["max_atom_displacement_ang"], s[0].distance(t[0]), places=4)
        self.assertAlmostEqual(np.linalg.norm(path[1][1][0].coords), s[0].distance(t[0])/2)

    def test_passivation(self):
        s, _ = ops.generate_slab(self.si, [1, 1, 1], n_layers=12)
        s, r = ops.passivate_surface(s, which="top", expected_coordination={"Si": 4},
                                     neighbor_cutoff=2.6, bond_length=1.42)
        self.assertGreater(r["n_passivant_added"], 0)
        t, a = ops.passivate_surface(s, which="top", expected_coordination={"Si": 4})
        self.assertEqual(len(s), len(t))
        self.assertEqual(a["n_passivant_added"], 0)

    def test_write(self):
        with tempfile.TemporaryDirectory() as w:
            p = io.save(self.si, Path(w)/"Si.vasp")
            raw = p.read_bytes()
            with patch.object(io, "_write", side_effect=ValueError("simulated")):
                self.assertRaises(ValueError, io.save, self.g, p)
            self.assertEqual(p.read_bytes(), raw)
            self.assertEqual(len(io.load(p)), 8)
            self.assertEqual(io.save(self.si, p).read_bytes(), raw)

    def test_database(self):
        for r in ([5, 2], [float("inf"), 5], [1]):
            self.assertRaises(ValueError, matdb._as_range, r)
            self.assertRaises(ValueError, mpapi.search, key="fixture", band_gap=r)
        with patch.object(mpapi, "_get", return_value={"data": [{"material_id": "mp-149",
                           "structure": self.si.as_dict()}]}) as request:
            self.assertEqual(mpapi.search(key="fixture", nsites=[2, 8])["n_results"], 1)
            self.assertEqual(request.call_args.args[1]["nsites_max"], 8)
            self.assertEqual(len(mpapi.get_structure("mp-149", key="fixture")[0]), 8)

    def test_interface(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = str(io.save(self.sic, Path(tmp)/"film.vasp"))
            b = str(io.save(self.si, Path(tmp)/"sub.vasp"))
            args = dict(film_path=a, substrate_path=b, film_miller=[0, 0, 1],
                        substrate_miller=[0, 0, 1], max_area=100, max_strain=.05)
            survey = server.make_interface(**args, film_planes=8, substrate_planes=12)
            self.assertEqual(survey["status"], "needs_selection")
            r = server.make_interface(**args, candidate=0)
            self.assertEqual((r["film_planes"], r["substrate_planes"]), (8, 12))
            self.assertTrue(ops._enumerate_interfaces.cache_info().hits)
            second = server.list_interface_matches(**args, film_planes=12, substrate_planes=12)
            self.assertNotEqual(survey["selection_token"], second["selection_token"])
            Path(a).write_text(Path(a).read_text()+"\n")
            self.assertEqual(server.make_interface(**args, candidate=0)["status"], "needs_selection")
            self.assertRaises(ValueError, server.list_interface_matches, **args, film_planes=7)

    def test_selections(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(selector, "_selection_dir", return_value=Path(tmp)):
            selector.record_atom_selection("fixture", [2, 0, 0])
            self.assertEqual(server.read_atom_selection("fixture")["sites_1based"], [1, 3])
            self.assertRaises(ValueError, selector.record_selection, "example", -1, "film", False)
            selector.record_selection("example", 0, "film", False)
            self.assertEqual(server.read_interface_selection("example")["candidate"], 0)
            selector.record_survey_meta("twist", [{"candidate": 0, "i": 1, "j": 2}])
            selector.record_selection("twist", 0, "film", False)
            self.assertEqual(server.read_twist_selection("twist")["j"], 2)

    def test_ab_cap(self):
        x = Structure(np.diag([3, 3, 21]), ["Si", "C"]*2,
                      [[0, 0, 0], [1, 1, 1], [0, 0, 3], [1, 1, 4]], coords_are_cartesian=True)
        y, _ = ops.cap_slab_bottom(x)
        self.assertAlmostEqual(io.normal_clearance(x), io.normal_clearance(y))
        self.assertAlmostEqual(y[-1].z, 0)
        self.assertEqual(y[-1].specie.symbol, "C")
        self.assertAlmostEqual(y[0].z, 2)
        x = Structure(x.lattice, ["Mg"]*4, x.frac_coords)
        y, _ = ops.cap_slab_bottom(x)
        self.assertTrue(np.allclose(y[-1].frac_coords[:2], y[1].frac_coords[:2]))

    def test_vacuum_tilt(self):
        x = Structure([[3, 0, 1], [0, 4, 0], [-4, 0, 12]], ["Si"]*2,
                      [[0, 0, .4], [.3, .4, .52]])
        y, _ = ops.add_vacuum(x, 14)
        self.assertAlmostEqual(io.normal_clearance(y), 14)
        self.assertAlmostEqual(min(y.frac_coords[:, 2]), 0)
        self.assertAlmostEqual(y[0].distance(y[1]), x[0].distance(x[1]))

    def test_exact_limit(self):
        import gzip
        import json
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"test.gz"
            with gzip.open(path, "wt") as f:
                for i in range(2):
                    f.write(json.dumps({"material_id": f"mp-{i}", "elements": ["Si"]})+"\n")
            for limit in (1, 2):
                fast = matdb.search(db_path=path, limit=limit)
                self.assertEqual(fast["truncated"], limit == 1)
                with patch.object(matdb, "_artifact_path", return_value=None):
                    self.assertEqual(fast, matdb.search(db_path=path, limit=limit))
