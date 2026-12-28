# Modeling parameters and geometry checks

Use these settings to specify which atoms and layers a tool should modify.
To reproduce a structure, keep the input files, tool parameters and MASON
version with the output.

## Slab thickness and termination

With `generate_slab`, set `n_layers` to the number of atomic planes you want.
MASON increases the parent slab thickness if necessary and keeps the top
`n_layers` planes by default. A gap greater than 0.5 Å separates adjacent
planes. For rumpled surfaces and high-index cuts, compare the plane count
with the atomic coordinates.

- For a compact group of planes such as S–Mo–S, use `layer_policy="tightest"`.
  This can change the termination. Check `top_species` and `bottom_species` after cutting.
- Use `repeat=[3,3]` for a 3 × 3 in-plane supercell.
- Set `fixed_bottom_layers` to freeze an exact number of bottom planes.
  This value takes precedence over `fix_bottom_fraction`.

## Atom selection, constraints and vacancies

Site arguments use one-based numbering. For example, `"O3"` selects the third
oxygen atom and `"#3"` selects the third atom in the file. Use `sites_1based`
when passing a selection to another tool. The output fields `indices`,
`rep_index`, `removed_index` and `site_index` use zero-based numbering.
Check the numbering after saving a POSCAR because grouping atoms by element
can change their order.

- In `set_selective_dynamics`, layer modes count planes along the surface normal.
  The `z_window` selector uses Cartesian z coordinates in Å. Use `mode="clear"`
  to release all constraints.
- In `make_vacancy`, use `surface="top"` or `surface="bottom"` to remove the
  first matching atom in the outermost plane. If the plane contains
  inequivalent sites, specify the atom with `site`.

## Surface passivation

Set `which="top"` or `which="bottom"` in `passivate_surface` to treat one face.
MASON uses the midpoint of the host slab to distinguish the two
faces. For a single host element, you can specify `neighbor_cutoff` in Å.
Use `bond_length` to set the passivating bond length in Å. Inspect
`unpassivated` and check the coordination of the surface atoms.

## Interface matching

Start with bulk structures and run `list_interface_matches`. Compare the
contact species, plane counts, atom counts and strain for each candidate.

- `film_thickness` and `substrate_thickness` count repeats. To specify exact
  plane counts, set `film_planes` and `substrate_planes`. These take precedence
  and must correspond to whole repeats.
- For manual selection, `make_interface` uses the matching parameters from
  the survey by default. Repeat the survey if you change the inputs.
- With `selection_policy="auto"`, MASON chooses the lowest von Mises strain
  within the atom budget and breaks ties by choosing the smaller cell.
  If no candidate fits, MASON searches the full list. Check
  `atom_budget_exceeded` before accepting the result.

## Geometry validation

For a contiguous slab, give `validate_geometry` a positive integer
`expected_layers` if you know the plane count. Set `expected_top` and
`expected_bottom` to one element each to check the terminations.
Check lateral registry, bulk stacking, energetic stability and electrostatic
polarity separately. A formal polarity analysis requires oxidation states.

## Interpolation

For fixed-cell interpolation, `interpolate_structures` uses the shortest
Cartesian displacement under periodic boundary conditions. Keep the atom
order identical in both endpoints. Supply intermediate structures if the
intended diffusion path follows a longer route.

## Running the tests

Install the package dependencies and run these commands from the repository root.

```bash
python -B -m unittest discover -s tests
python -B tests/all_tools.py
```

The second command starts a local MCP server and checks all 39 tools over
stdio with temporary files and local sample data. It requires no language
model or API key.
