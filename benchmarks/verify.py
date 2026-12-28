"""Geometry checks from bulk coordinates and integer nets. Accepts equivalent lateral origins."""

import argparse
import itertools
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from audit import base, free, groups, hydrogen, interface_options, load, near, same
from pymatgen.core import Structure

SLABS = {"T3b": (2, 18, 5, 15)}
INTERFACES = {"T8a": (280, 540, 16, 20, 2.35, 18)}


def slab_check(path, top, t):
    dim, n, b, vac = SLABS[t]
    s = load(path)
    a = load(base / "inputs/sic_conventional_input.vasp").lattice.a
    g = groups(s)
    h = [s.cart_coords[y, 2].mean() for y in g]
    assert [len(y) for y in g] == [dim**2] * (n - 1) + [dim**2 - 1], "plane counts"
    assert (
        near(h[0], 0)
        and near(s.lattice.c - h[-1], vac)
        and near(s.lattice.matrix[:2, 2], 0)
        and near(s.lattice.matrix[2, :2], 0)
    ), "origin, normal or vacuum"
    flags = np.ones((len(s), 3), bool)
    flags[np.concatenate(g[:b])] = False
    assert np.array_equal(s.site_properties["selective_dynamics"], flags), "constraints"
    # C planes at x+y+z=k, Si at k+3/4. Each is a triangular net with one site per primitive cell.
    primitive = np.array([[0.5, -0.5, 0], [0.5, 0, -0.5], [1, 1, 1]]) * a
    species = []
    xyz = []
    for j in range(n):
        layer = j + int(top == "C")
        sym = "Si" if layer % 2 else "C"
        x = np.array([layer // 2, 0.0, 0.0]) + (0.25 if sym == "Si" else 0)
        assert all(s[i].specie.symbol == sym for i in g[j]), "termination"
        for u, w in itertools.product(range(dim), repeat=2):
            if j == n - 1 and u == 0 and w == 0:
                continue
            species.append(sym)
            xyz.append(x * a + u * primitive[0] + w * primitive[1])
    L = primitive * np.array([dim, dim, 1])[:, None]
    proj = np.array(xyz) @ np.ones(3) / np.sqrt(3)
    L[2] = np.ones(3) * (vac + np.ptp(proj)) / np.sqrt(3)
    r = Structure(L, species, xyz, coords_are_cartesian=True, to_unit_cell=True)
    assert near(np.diff(h), np.diff(sorted(set(np.round(proj, 6))))) and same(s, r), (
        "bulk stacking or spacings"
    )


def layer_net(q, planes, step, side, film, c):
    # Find a square supercell for the selected match.
    u, v = next(
        (u, v) for u in range(1, q + 1) for v in range(u + 1) if u * u + v * v == q
    )
    mat = np.array([[u, v], [-v, u]])
    inv = np.linalg.inv(mat)
    pts = np.array(list(itertools.product(range(-q, q + 1), repeat=2))) @ inv
    pts = pts[((pts >= -1e-7) & (pts < 1 - 1e-7)).all(axis=1)]
    assert len(pts) == q
    coords = []
    species = []
    for j in range(planes):
        offset = np.array([[0, 0], [0.5, 0], [0.5, 0.5], [0, 0.5]])[j % 4] @ inv
        coords.extend([[x, y, step * j / c] for x, y in pts + offset])
        species.extend(["C" if film and j % 2 == 0 else "Si"] * q)
    return Structure(np.diag([side, side, c]), species, coords, to_unit_cell=True)


@lru_cache(None)
def expected(t):
    ar, cap, f, b, gap, vac = INTERFACES[t]
    _, _, m, n = interface_options(ar, cap, f, b)[0]
    a = load(base / "inputs/sic_conventional_input.vasp").lattice.a
    side = 5.431 * math.sqrt(n / 2)
    c = (f - 1) * a / 4 + (b - 1) * 5.431 / 4 + gap + vac
    return (
        m,
        n,
        layer_net(n, b, 5.431 / 4, side, False, c),
        layer_net(m, f, a / 4, side, True, c),
    )


def check(t, path, other=None):
    if not __debug__:
        raise RuntimeError("Run without -O")
    try:
        if t in SLABS:
            for p, el in [(path, "Si"), (other, "C")]:
                slab_check(p, el, t)
        elif t in INTERFACES:
            s = load(path)
            g = groups(s)
            z = s.cart_coords[:, 2]
            h = [z[layer].mean() for layer in g]
            ar, cap, f, b, gap, vac = INTERFACES[t]
            m, n, substrate, film = expected(t)
            assert [len(y) for y in g] == [n] * b + [m] * f and free(s), (
                "counts or flags"
            )
            assert (
                near(s.lattice.matrix[:2, 2], 0)
                and near(s.lattice.matrix[2, :2], 0)
                and near(h[b] - h[b - 1], gap)
                and near(s.lattice.c - np.ptp(z), vac)
            ), "orientation, gap or vacuum"
            assert all(s[i].specie.symbol == "C" for i in g[b]), "contact species"
            for layers, r in [(g[:b], substrate), (g[b:], film)]:
                idx = np.concatenate(layers)
                x = Structure(s.lattice, [s[i].specie for i in idx], s.frac_coords[idx])
                assert same(x, r), "layer net"
        elif t == "T9b":
            assert hydrogen(path, "510")["ok"], "Si-H geometry"
        else:
            raise KeyError(t)
        return True, ""
    except Exception as e:
        return False, str(e)


if __name__ == "__main__":
    tasks = json.loads((base / "formal/tasks.json").read_text())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=tasks)
    parser.add_argument(
        "directory", type=Path, help="Directory containing the submitted POSCAR file(s)"
    )
    args = parser.parse_args()
    task = tasks[args.task]
    paths = [args.directory / task[key] for key in ("output", "second") if key in task]
    if not all(p.is_file() for p in paths):
        parser.error("Expected " + ", ".join(str(p) for p in paths))
    ok, reason = check(args.task, *paths)
    print("PASS" if ok else "FAIL: " + (reason or "geometry check failed"))
    if args.task == "T9b":
        print(hydrogen(paths[0], "510"))
    raise SystemExit(0 if ok else 1)
