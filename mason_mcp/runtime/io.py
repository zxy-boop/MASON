"""Structure I/O — backend decision: pymatgen first, ASE fallback (BACKENDS.md §1–2)."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from pymatgen.core import Structure

# Formats pymatgen writes natively; everything else goes through ASE.
_PMG_WRITE = {"poscar", "vasp", "cif", "json", "xsf"}


def load(path: str | Path) -> Structure:
    """Read any structure file. pymatgen native parse first; ASE's ~100 formats as fallback."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"structure file not found: {path}")
    try:
        return Structure.from_file(path)
    except Exception as pmg_err:  # noqa: BLE001 — deliberate fallback boundary
        try:
            import ase.io
            from pymatgen.io.ase import AseAtomsAdaptor

            atoms = ase.io.read(str(path))
            return AseAtomsAdaptor.get_structure(atoms)
        except Exception as ase_err:  # noqa: BLE001
            raise ValueError(
                f"neither pymatgen nor ASE could parse {path}: "
                f"pymatgen: {pmg_err}; ase: {ase_err}"
            ) from ase_err


def save(structure: Structure, path: str | Path, fmt: str | None = None) -> Path:
    """Write a structure. POSCAR/CIF via pymatgen (native); other formats via ASE.

    POSCAR species are GROUPED by element (user rule, 2026-07-17: layered
    builds otherwise interleave the species line — "Pd O Pd O …" with 8
    POTCAR blocks and unwritable MAGMOM counts). get_sorted_structure sorts
    by electronegativity; Python sorts are stable, so within an element the
    original (z-layer) order — and every per-site property, including the
    frozen-bottom selective_dynamics flags — rides along. Artifacts are the
    exchange contract, so tools that report site indices load from the file
    and stay consistent with the grouped order."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fmt = (fmt or _infer_fmt(path)).lower()
    if not len(structure) or not np.isfinite(structure.frac_coords).all():
        raise ValueError("cannot save empty or non-finite coordinates")
    # Same filesystem, same final suffix, no partial output on writer failure.
    with TemporaryDirectory(dir=path.parent) as tmp:
        pending = Path(tmp) / path.name
        _write(structure, pending, fmt)
        pending.replace(path)
    return path


def _write(structure, path, fmt):
    if fmt in _PMG_WRITE:
        if fmt in ("vasp", "poscar"):
            structure = structure.get_sorted_structure()
        structure.to(filename=str(path), fmt="poscar" if fmt == "vasp" else fmt)
    else:
        import ase.io
        from pymatgen.io.ase import AseAtomsAdaptor

        ase.io.write(str(path), AseAtomsAdaptor.get_atoms(structure), format=fmt)


def _infer_fmt(path: Path) -> str:
    suffix = path.suffix.lower().lstrip(".")
    if suffix in ("vasp", ""):
        return "poscar"
    return suffix


def slab_normal(structure: Structure) -> np.ndarray:
    """Unit normal to the a,b plane pointing towards increasing fractional c."""
    a, b, c = structure.lattice.matrix
    normal = np.cross(a, b)
    if normal @ c < 0:
        normal = -normal
    return normal / np.linalg.norm(normal)


def slab_layers(structure: Structure, tol: float = 0.5) -> list[list[int]]:
    """Group contiguous planes from bottom to top by normal separation in Å."""
    if not len(structure):
        return []
    heights = structure.cart_coords @ slab_normal(structure)
    order = np.argsort(heights, kind="stable")
    cuts = np.flatnonzero(np.diff(heights[order]) > tol + 1e-9) + 1
    return [layer.tolist() for layer in np.split(order, cuts)]


def normal_clearance(structure):
    """Separation between contiguous slabs measured normal to a,b."""
    mat = structure.lattice.matrix
    height = structure.volume / np.linalg.norm(np.cross(*mat[:2]))
    return float(height * (1 - np.ptp(structure.frac_coords[:, 2])))


def describe(structure: Structure) -> dict:
    """Uniform structure summary used by every tool result."""
    lat = structure.lattice
    comp = structure.composition
    z = [s.coords[2] for s in structure]
    z_span = round(max(z) - min(z), 4) if z else 0.0
    return {
        "formula": comp.reduced_formula,
        "formula_full": str(comp.formula),
        "n_sites": len(structure),
        "species": {str(el): int(n) if float(n).is_integer() else float(n) for el, n in sorted(comp.items(), key=lambda kv: str(kv[0]))},
        "lattice": {
            "abc": [round(x, 4) for x in lat.abc],
            "angles": [round(x, 2) for x in lat.angles],
            "volume": round(lat.volume, 4),
        },
        "slab_z_span": z_span,
        "vacuum_along_c": round(normal_clearance(structure), 4) if z else None,
    }
