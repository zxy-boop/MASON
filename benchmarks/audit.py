"""Local, offline grading of submitted POSCARs. Does not import or call MASON."""

import itertools
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from pymatgen.analysis.elasticity.strain import Deformation
from pymatgen.analysis.interfaces.zsl import ZSLGenerator
from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.io.vasp.inputs import Poscar

base = Path(__file__).resolve().parent


def load(file):
    return Poscar.from_file(str(file), check_for_potcar=False).structure


def free(x):
    return bool(np.all(x.site_properties.get("selective_dynamics", True)))


def near(x, y, e=1e-3):
    return bool(np.allclose(x, y, atol=e, rtol=0))


def same(s, t):
    if len(s) != len(t) or s.composition != t.composition:
        return False
    return bool(
        StructureMatcher(
            ltol=1e-4,
            stol=1e-3,
            angle_tol=0.02,
            primitive_cell=False,
            scale=False,
            attempt_supercell=False,
            allow_subset=False,
        ).fit(s, t)
    )


def groups(s):
    z = s.cart_coords[:, 2]
    order = np.argsort(z)
    return np.split(order, np.where(np.diff(z[order]) > 0.5)[0] + 1)


@lru_cache(None)
def interface_options(area=200, budget=500, film=12, sub=16):
    a, b = [
        load(base / ("inputs/" + n + ".vasp")).lattice.a / math.sqrt(2)
        for n in ("sic_conventional_input", "si_bulk")
    ]
    v = np.eye(3)[:2]
    options = set()
    for match in ZSLGenerator(
        max_area=area,
        max_area_ratio_tol=0.09,
        max_length_tol=0.03,
        max_angle_tol=0.01,
        bidirectional=False,
    )(v * a, v * b):
        sizes = [
            np.linalg.norm(np.cross(*vec))
            for vec in (match.film_sl_vectors, match.substrate_sl_vectors)
        ]
        m, n = round(sizes[0] / a**2), round(sizes[1] / b**2)
        strain = float(
            Deformation(
                match.match_transformation
            ).green_lagrange_strain.von_mises_strain
        )
        if (
            strain <= 0.04
            and film * m + sub * n <= budget
            and max(sizes) <= area + 1e-6
        ):
            options.add((round(strain, 6), film * m + sub * n, m, n))
    return sorted(options)


def hydrogen(file, facet="211", length=1.42):
    if not file.exists():
        return dict(ok=False, reason="no_file")
    try:
        s = load(file)
        ref = load(base / f"inputs/Si{facet}.vasp")
        hosts = [i for i, a in enumerate(s) if a.specie.symbol == "Si"]
        hh = [i for i, a in enumerate(s) if a.specie.symbol == "H"]
        d = ref.lattice.get_all_distances(ref.frac_coords, s.frac_coords[hosts])
        c = dict(
            cell=near(s.lattice.matrix, ref.lattice.matrix, 1e-4),
            free=free(s),
            host=len(hosts) == len(ref) and np.all(np.min(d, axis=1) < 1e-4),
            elements=len(s) == len(hosts) + len(hh),
        )
        z = s.cart_coords[hosts, 2]
        mid = (z.min() + z.max()) / 2
        counts = [0, 0]
        used = []
        angles = []
        bonds = []
        ok = True
        for i in hosts:
            nn = s.get_neighbors(s[i], 2.6)
            si = [j for j in nn if j.specie.symbol == "Si"]
            hy = [j for j in nn if j.specie.symbol == "H" and j.nn_distance < 1.8]
            deficit = 4 - len(si) if s[i].z > mid else 0
            if len(hy) != deficit:
                ok = False
            if deficit in [1, 2]:
                counts[deficit - 1] += 1
                used.extend(j.index for j in hy)
                bonds.extend(j.nn_distance for j in hy)
                vec = np.array(
                    [(j.coords - s[i].coords) / j.nn_distance for j in si + hy]
                )
                angles.extend(
                    abs(
                        np.rad2deg(np.arccos(np.clip(u @ v, -1, 1)) - np.arccos(-1 / 3))
                    )
                    for u, v in itertools.combinations(vec, 2)
                )
        c.update(
            coordination=ok,
            each_H_once=sorted(used) == hh,
            length=len(bonds) > 0 and near(bonds, length),
            angles=len(angles) > 0 and max(angles) < 0.1,
        )
        ds = s.distance_matrix[np.ix_(hh, hh)]
        np.fill_diagonal(ds, np.inf)
        m = dict(
            n=len(s),
            H=len(hh),
            SiH=counts[0],
            SiH2=counts[1],
            max_dev_deg=float(max(angles, default=180)),
            minHH=float(ds.min()) if len(hh) > 1 else None,
        )
        return dict(
            ok=bool(all(c.values())),
            checks={k: bool(v) for k, v in c.items()},
            metrics=m,
        )
    except Exception as e:
        return dict(ok=False, reason=str(e)[:200])
