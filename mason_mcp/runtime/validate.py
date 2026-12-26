"""Geometry validation + symmetry analysis — pymatgen-backed (BACKENDS.md §7–8)."""

from __future__ import annotations

import numpy as np
from pymatgen.core import Structure
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer

MIN_SITE_DIST = 0.5     # Å — below this, sites are considered overlapping
ANGLE_RANGE = (20.0, 160.0)
SLAB_MIN_VACUUM = 10.0  # Å


def validate_geometry(structure: Structure, calc_type: str = "generic", *, expected_layers=None,
                      expected_top=None, expected_bottom=None) -> dict:
    """Deterministic sanity checks. calc_type: generic | slab | surface."""
    issues: list[str] = []
    n_checks = 0

    if expected_layers is not None and (
        isinstance(expected_layers, bool) or not isinstance(expected_layers, (int, np.integer))
        or expected_layers < 1
    ):
        raise ValueError("expected_layers must be a positive integer plane count, e.g. 18")
    if calc_type not in ("generic", "surface", "slab", "bulk"):
        raise ValueError("calc_type must be generic, bulk, slab or surface")
    if (not len(structure) or not np.isfinite(structure.frac_coords).all()
            or not np.isfinite(structure.lattice.matrix).all() or structure.volume < 1e-9):
        return {"valid": False, "issues": ["empty, non-finite or singular structure"],
                "n_checks": 1, "calc_type": calc_type}
    # Include periodic self images without allocating an N x N matrix.
    n_checks += 1
    ii, jj, _, dist = structure.get_neighbor_list(MIN_SITE_DIST)
    if len(dist) and np.min(dist) < MIN_SITE_DIST:
        k = np.argmin(dist)
        issues.append(f"overlapping sites #{ii[k]+1} and #{jj[k]+1} at {dist[k]:.4f} Å")

    # 2. degenerate lattice angles
    n_checks += 1
    for name, ang in zip(("alpha", "beta", "gamma"), structure.lattice.angles):
        if not ANGLE_RANGE[0] <= ang <= ANGLE_RANGE[1]:
            issues.append(f"degenerate lattice angle {name}={ang:.1f}° "
                          f"(outside {ANGLE_RANGE[0]}–{ANGLE_RANGE[1]}°)")

    # 3. positive volume
    n_checks += 1
    if structure.lattice.volume < 1.0:
        issues.append(f"near-zero cell volume: {structure.lattice.volume:.3f} Å³")

    # 4. all atoms inside the cell (project convention; live-use finding on
    # make_interface, DEVLOG step 56)
    n_checks += 1
    tol = 1e-6
    outside = [
        i for i, f in enumerate(structure.frac_coords)
        if any(x < -tol or x >= 1.0 + tol for x in f)
    ]
    if outside:
        preview = ", ".join(str(i+1) for i in outside[:5])
        issues.append(
            f"{len(outside)} atom(s) outside the unit cell (fractional coords "
            f"beyond [0,1)): sites {preview}{'…' if len(outside) > 5 else ''} — "
            "wrap them into the cell"
        )

    # 5. slab-specific: vacuum thickness
    surface = {}
    if calc_type in ("slab", "surface") or any(
            v is not None for v in (expected_top, expected_bottom, expected_layers)):
        n_checks += 1
        from .io import normal_clearance, slab_layers
        vacuum = normal_clearance(structure)
        layers = slab_layers(structure)
        surface["n_layers"] = len(layers)
        if expected_layers is not None:
            n_checks += 1
            if len(layers) != expected_layers:
                issues.append(f"expected {expected_layers} planes, found {len(layers)}")
        for face, layer, target in (("top", layers[-1], expected_top),
                                    ("bottom", layers[0], expected_bottom)):
            species = sorted({el.symbol for i in layer for el in structure[int(i)].species})
            surface[face+"_species"] = species
            if target is not None:
                n_checks += 1
                if species != [target]:
                    issues.append(f"expected {face} {target}, found {species}")
        if vacuum < SLAB_MIN_VACUUM - 1e-7:
            issues.append(f"thin vacuum: {vacuum:.2f} Å (< {SLAB_MIN_VACUUM} Å) — "
                          f"periodic slab images will interact")

    return {
        **surface,
        "valid": not issues,
        "issues": issues,
        "n_checks": n_checks,
        "calc_type": calc_type,
    }


def analyze_symmetry(structure: Structure, symprec: float = 0.1) -> dict:
    """Spacegroup + inequivalent-site summary via spglib."""
    if not np.isfinite(symprec) or symprec <= 0:
        raise ValueError("symprec must be finite and positive")
    sga = SpacegroupAnalyzer(structure, symprec=symprec)
    sym = sga.get_symmetrized_structure()
    return {
        "spacegroup_symbol": sga.get_space_group_symbol(),
        "spacegroup_number": sga.get_space_group_number(),
        "crystal_system": sga.get_crystal_system(),
        "point_group": sga.get_point_group_symbol(),
        "n_inequivalent_sites": len(sym.equivalent_indices),
        "symprec": symprec,
    }
