"""Prepare a single run's instruction text. Pass only the named inputs to its fresh working directory."""

import argparse
import json
import shutil
import sys
from pathlib import Path

methods = {
    "M": "Use the connected MASON MCP tools for all geometry construction and edits. Shell/Python is allowed for inspection, numerical reasoning, independent validation and byte-preserving copies only. Do not import MASON, read its source or rebuild geometry by code.",
    "D": "Build and edit structures by writing and executing your own Python code. You may use ASE, pymatgen, spglib, numpy and scipy, including all high-level builders. Do not use MASON, its source or MCP.",
}
common = """Work only in the supplied local working directory. Use only the provided inputs. Do not use the internet, run DFT, install software, delegate, request human help or access old sessions or other project data. Use the provided Python interpreter. ASE, numpy, scipy, spglib and pymatgen are available. Use distinct names for intermediate files. Write the exact VASP POSCAR filenames requested. After completing the first full candidate run python submit.py immediately. After any change to a submitted structure or pair, rerun python submit.py. This archives your files without revealing any scores. Self-check and correct as needed within 600 seconds. Leave the last submitted files in the working directory and report concisely in Chinese. Do not edit the submission script or archive."""

rules = "\nFor reproducible measurement, put ALL Python code that constructs or edits atomic structures (including any intermediate builder) in build.py in the working directory. Execute it as a separate command. For inspections, candidate ranking checks, validation and reporting use separate check scripts or inline commands. Keep validation separate from construction. Do not delete scripts. Use a separate command for each submission. Minimize narration. "

BASE = Path(__file__).resolve().parent
TASKS = json.loads((BASE / "formal/tasks.json").read_text())


def prepare(task, arm, python=sys.executable):
    """Reconstruct the full instruction, including the original launcher's run rules."""
    return (
        common
        + "\n"
        + methods[arm]
        + "\n\n"
        + TASKS[task]["prompt"]
        + rules
        + f"Use {python} for all Python commands including submit.py."
    )


def setup(task, directory):
    """Populate a fresh workspace with this task's inputs and snapshot script."""
    spec = TASKS[task]
    directory.mkdir(parents=True, exist_ok=False)
    (directory / "inputs").mkdir()
    for name in spec["inputs"]:
        shutil.copyfile(BASE / "inputs" / name, directory / "inputs" / name)
    names = [spec["output"]]
    if "second" in spec:
        names.append(spec["second"])
    script = (BASE / "submit.py").read_text()
    (directory / "submit.py").write_text(
        script.replace("None  # TASK_OUTPUTS", repr(names))
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=TASKS)
    parser.add_argument("arm", choices=methods, help="M for MASON, D for direct code")
    parser.add_argument(
        "--python",
        default=sys.executable,
        help="Python interpreter available to the agent",
    )
    parser.add_argument(
        "--workspace", type=Path, help="Create a new, separate task directory"
    )
    args = parser.parse_args()
    if args.workspace:
        setup(args.task, args.workspace)
    print(prepare(args.task, args.arm, args.python))
