# Structure-building benchmark

Section 4.2 compares the same agent using MASON (M) or writing Python code directly (D). Each task has a fixed set of input structures and geometric requirements. The same offline scripts evaluate both methods. They read the submitted POSCAR files and do not import MASON or grade the agent's written report.

[Task prompts](formal/tasks.json) · [Full prompt generator](protocol.py) · [Input structures](inputs/) · [Geometry checks](verify.py) · [Numerical criteria](audit.py)

## Tasks and acceptance criteria

| ID | Task | Required files |
| --- | --- | --- |
| T9b | Passivate the upper face of Si(510) | `hydrogenated.vasp` |
| T8a | Match C-terminated SiC(001) to Si(001) | `interface.vasp` |
| T3b | Create a surface vacancy in each of two 3C-SiC(111) terminations | `Si_top.vasp` and `C_top.vasp` |

The checks assess unrelaxed starting structures. A pass means that all implemented geometric checks for the task succeeded. It makes no claim about energetic stability. Equivalent configurations can pass without identical POSCAR text.

### T9b · Passivation

Keep the input lattice and all 300 Si sites within 0.0001 Å. Leave all atoms free. The only added species is H. The checker counts periodic Si neighbours within 2.6 Å. For each Si above the slab midpoint, the number of H neighbours closer than 1.8 Å must equal four minus the Si neighbour count. The lower face must remain bare. Each H must belong to exactly one completed site.

Si–H bonds must measure 1.420 ± 0.001 Å. Each angle at a completed site must deviate by less than 0.1° from the ideal tetrahedral angle. The checker also reports the shortest H–H distance without applying a pass threshold to it.

### T8a · Interface

Use the primitive (001) surface nets. The checker repeats the ZSL search with `max_area_ratio_tol=0.09`, `max_length_tol=0.03`, `max_angle_tol=0.01` and `bidirectional=False`. The limits are 280 Å² on each side, 4% film-to-substrate von Mises strain from the Green–Lagrange strain tensor and 540 atoms. Rank by strain rounded to six decimal places, then by atom count.

The selected match has 20 Si planes with five atoms each below 16 SiC planes with eight atoms each. Keep the Si in-plane lattice unchanged and strain the SiC film to match. The contact plane of SiC must be C. Use a 2.35 Å gap and 18 Å of total vacuum. Leave all atoms free. The checker compares the two slabs separately with the expected lattices and stacking, allowing independent lateral translations. It does not rank interface registries by energy.

### T3b · Surface vacancies

Use the same +[111] normal and both bulk truncations. Each 2 × 2 slab starts with 18 consecutive planes of four atoms. Remove one atom from any equivalent site in the top plane. The resulting slabs each have 71 atoms. The checker verifies the species sequence, layer spacings and lateral stacking against the input bulk crystal. Place the bottom plane at zero height, use 15 Å of total vacuum and fix only the lowest five planes in all directions. Both files must pass together.

For T8a and T3b, place the in-plane vectors in the xy plane and the third vector along the surface normal. The checker splits planes at successive height differences above 0.5 Å. Its direct length comparisons use an absolute tolerance of 0.001 Å. Structure matching uses pymatgen's `StructureMatcher` with `ltol=0.0001`, `stol=0.001` and `angle_tol=0.02` degrees, without rescaling, primitive reduction or supercell expansion. The site tolerance is relative to the average free length per atom.

## Generate prompts and check a submission

Run these commands from this directory in a Python 3.12 environment. The [pinned dependencies](requirements.txt) reproduce the evaluation environment. The scripts require no model credentials.

```sh
python -m pip install -r requirements.txt
python protocol.py T9b M --workspace ../passivation-M
python protocol.py T9b D --workspace ../passivation-D
```

Each command prints the full prompt and creates a fresh directory containing the named inputs and a [submission script](submit.py). Omit `--workspace` to print the prompt alone. The original launcher supplied a temporary interpreter path. The generator uses the current interpreter unless you pass `--python /path/to/python`.

Give each agent only its prompt and its own workspace. In that workspace, the agent runs `python submit.py` after the first complete candidate and each revision. The script saves distinct snapshots in `.submissions/` without revealing scores. It does not launch an agent or enforce a time limit.

After the session, run the checker from this directory. For example, to compare the first and final submissions for passivation, run

```sh
python verify.py T9b ../passivation-M/.submissions/00001
python verify.py T9b ../passivation-M
```

For either other task, substitute the corresponding ID and directory. The checker returns exit code 0 for a pass and 1 for a failed geometry check. Run Python with assertions enabled.

## Session metrics

Each model completed three sessions per task and method, giving 27 sessions per method. The time limit was 600 s per session. The experiment checked the method and time limit separately from the geometry scripts.

- **Pass@1** is the fraction of sessions whose final submission passed within the time limit, allowing corrections during the session.
- **First-pass success rate** uses only the first complete submission.
- **Debugging attempts** are estimated from revised construction runs, retries after failed construction calls and changes to submitted structures. Duplicate events and read-only checks are excluded. These counts require session logs and cannot be inferred from a final POSCAR alone.

The tasks were used during tool development. After preliminary results were reviewed, the number of repetitions was reduced from ten to three. The first three pairs in the original randomised order for each model and task were retained, including failures.
