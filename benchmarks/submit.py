"""Single-session local submission snapshot. Run in the isolated test directory."""

import hashlib
import json
import time
from pathlib import Path


def submit():
    names = None  # TASK_OUTPUTS
    if not names:
        raise SystemExit("Use protocol.py --workspace to prepare this script.")
    assert all(Path(n).name == n for n in names)
    paths = [Path(n) for n in names]
    if not all(
        p.is_file() and not p.is_symlink() and p.stat().st_size >= 64 for p in paths
    ):
        raise SystemExit("Incomplete candidate.")
    data = [p.read_bytes() for p in paths]
    ids = [hashlib.sha256(x).hexdigest() for x in data]
    d = Path(".submissions")
    d.mkdir(exist_ok=True)
    f = sorted(d.glob("*/manifest.json"))
    if not f or json.loads(f[-1].read_text())["sha256"] != ids:
        w = d / ("%05d" % (len(f) + 1))
        w.mkdir()
        for n, b in zip(names, data):
            (w / n).write_bytes(b)
        (w / "manifest.json").write_text(
            json.dumps(dict(time_ns=time.time_ns(), files=names, sha256=ids))
        )
    print("Archived.")


if __name__ == "__main__":
    submit()
