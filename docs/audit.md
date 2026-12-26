# Changes in MASON 1.0.3

This release retains all 39 tool names. Use the same version and input parameters when reproducing structures.

- The workbench opens in English, including when the browser previously saved another interface language.
- To release all atomic constraints, use mode="clear" in set_selective_dynamics. Plane selection and geometry checks use the surface normal. The z_window selector still uses Cartesian z.
- In validate_geometry, expected_layers is a positive integer plane count. Omit it if unknown.

## Changes affecting reproducibility

- generate_slab keeps the top n atomic planes by default. It increases the parent thickness when necessary. To reproduce the compact window used in 1.0.2, set layer_policy to tightest and start with a sufficiently thick slab. A gap greater than 0.5 Å separates neighboring planes. Inspect the counts and termination after cutting. For rumpled structures and high-index cuts, check this convention against the actual coordinates. Optional repeat and fixed_bottom_layers control in-plane repeats and the exact number of frozen planes. An explicit layer count overrides the frozen fraction.
- make_vacancy accepts surface set to top or bottom. This selects the first matching atom in the outermost plane. Specify the site explicitly when the plane has inequivalent sites. Site specifications and sites_1based use one-based numbering. Legacy indices, rep_index, removed_index and site_index fields retain their original zero-based convention. POSCAR grouping can change numbering between files.
- For interface matching use bulk inputs. film_thickness and substrate_thickness keep their original repeat convention. film_planes and substrate_planes request exact atomic planes and take precedence. Only whole repeats are supported. Survey rows report contact species, both plane counts and both atom counts. Recreate a survey after changing its inputs. Manual selection inherits compatible settings by default. Auto mode uses the supplied parameters and checks the full list. The existing budget fallback remains advisory. Check atom_budget_exceeded before accepting a result.
- passivate_surface can use a neighbor_cutoff in Å for one host element and an explicit bond_length in Å. Face selection uses the midpoint of the host slab. Check unpassivated and compare the actual bond geometry with the intended coordination.
- validate_geometry can check expected_layers and single-element expected_top and expected_bottom for a contiguous slab. It checks basic geometry. Bulk registry, energetic stability and electrostatic polarity require separate checks. Formal polarity requires oxidation states.
- Fixed-cell interpolation uses the shortest Cartesian displacement under periodicity. As before, endpoint atom order must match. For diffusion paths where the desired route is longer, specify intermediate images separately.

## Verification

Run from the project root in an environment with the package dependencies.

    python -B -m unittest discover -s tests
    python -B tests/all_tools.py

The second command starts a fresh local MCP service and checks all 39 tools over stdio using temporary files and a local Materials Project fixture. No model or API key is required.
