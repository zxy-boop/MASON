"""Run each registered tool over stdio in an isolated directory without API credentials."""
import asyncio
import gzip
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pymatgen.core import Structure

ROOT = Path(__file__).resolve().parents[1]


async def exercise(client, d):
    await client.initialize()
    registered = {t.name for t in (await client.list_tools()).tools}
    successes = set()

    async def run(name, **args):
        r = await client.call_tool(name, args)
        assert not r.isError, (name, r.content[0].text)
        data = next((json.loads(v.text) for v in r.content if v.type == "text"), {})
        assert isinstance(data, dict), name
        if "artifact" in data:
            out = Path(data["artifact"])
            assert out.is_file() and out.stat().st_size > 0
            if out.suffix == ".vasp":
                assert len(Structure.from_file(out)) == data["n_sites"], name
        if "interactive_html" in data:
            assert Path(data["interactive_html"]).stat().st_size > 1000
        successes.add(name)
        print("OK", name, flush=True)
        return data

    si = "si_bulk.vasp"
    g = "graphene.vasp"
    assert (await run("read_structure", path=si))["n_sites"] == 8
    assert (await run("analyze_symmetry", path=si))["spacegroup_number"] == 227
    assert (await run("list_inequivalent_sites", path=si))["n_classes"] == 1
    assert (await run("make_supercell", input_path=si, scaling=[2, 2, 2]))["n_sites"] == 64
    assert (await run("make_vacancy", input_path=si, site="#1"))["n_sites"] == 7
    sub = await run("substitute_atom", input_path=si, site="Si2", new_element="Ge")
    assert sub["species"]["Ge"] == 1
    assert (await run("make_interstitial", input_path=si, element="H"))["n_sites"] == 9
    await run("make_stacking_fault", input_path=si, shift=[0.1, 0.2])
    await run("make_grain_boundary", input_path="cu_bulk.vasp", rotation_axis=[1, 1, 1],
              rotation_angle=60, plane=[1, 1, 1])
    await run("reconstruct_surface", input_path=si, reconstruction="diamond_100_2x1")
    pt = await run("generate_slab", input_path="pt_bulk.vasp", miller=[1, 1, 1], n_layers=4)
    slab = pt["artifact"]
    assert pt["n_layers"] == 4
    assert (await run("validate_geometry", path=slab, calc_type="slab"))["valid"]
    await run("cap_slab_bottom", input_path=slab)
    await run("set_selective_dynamics", input_path=slab, mode="indices", indices=["#2"])
    await run("add_vacuum", input_path=slab, vacuum=18)
    await run("list_adsorption_sites", slab_path=slab)
    await run("make_molecule", molecule="CO", output_path="mol.vasp")
    await run("add_adsorbate", slab_path=slab, adsorbate="CO", anchor_element="C", repeat=[4, 4])
    await run("add_solvent", input_path=slab, count=1)
    await run("stack_structures", base_path=slab, addon_path=slab, gap=2.3, vacuum_above=14)
    surf = await run("generate_slab", input_path=si, miller=[1, 1, 1], n_layers=10)
    await run("passivate_surface", input_path=surf["artifact"], expected_coordination={"Si": 4})
    await run("make_nanoribbon", input_path=g, edge="armchair")
    await run("make_nanotube", input_path=g, n=6, m=6)
    await run("make_stacking", input_path=g, n_layers=3, stacking="ABC")
    pairs = await run("list_twist_pairs", input_path=g, max_index=3)
    await run("read_twist_selection", selection_token=pairs["selection_token"])
    await run("make_twisted_bilayer", input_path=g, i=1, j=2)
    angle = dict(input_path=g, angle_deg=21.7868, max_area=100)
    await run("list_twist_matches", **angle)
    await run("make_twisted_bilayer_zsl", **angle)
    pick = await run("select_atoms", structure_path=si)
    await run("read_atom_selection", selection_token=pick["selection_token"])
    args = dict(film_path=si, substrate_path=si, film_miller=[0, 0, 1],
                substrate_miller=[0, 0, 1], max_area=35)
    survey = await run("list_interface_matches", **args)
    await run("read_interface_selection", selection_token=survey["selection_token"])
    assert (await run("make_interface", **args, candidate=0))["n_sites"] > 0
    await run("convert_structure", input_path=si, output_path="crystal.cif")
    await run("render_structure", input_path=si, fmt="png")
    await run("interpolate_structures", input_start=si, input_end=si, n_images=3)
    with gzip.open(d/"sample.jsonl.gz", "wt") as fd:
        fd.write(json.dumps(dict(material_id="mp-149", formula_pretty="Si", elements=["Si"],
                                 nelements=1, nsites=8, symmetry=dict(number=227),
                                 structure=Structure.from_file(d/si).as_dict()))+"\n")
    assert (await run("search_materials", formula="Si", db_path="sample.jsonl.gz"))["n_results"] == 1
    await run("get_material", material_id="mp-149", db_path="sample.jsonl.gz")
    assert successes == registered and len(registered) == 39, registered-successes
    for name in sorted(registered):
        err = await client.call_tool(name, {"db_path": "missing.jsonl.gz"} if name == "search_materials" else {})
        assert err.isError, name
    assert (await run("read_structure", path=si))["n_sites"] == 8
    print(f"PASS {len(successes)} tools, {len(registered)} invalid requests, recovery OK")


async def main():
    with tempfile.TemporaryDirectory() as w:
        d = Path(w)
        for f in (ROOT/"examples").glob("*.vasp"):
            shutil.copy(f, d)
        env = dict(PYTHONPATH=str(ROOT), SEED_STATIC_PORT="0", SEED_STATIC_HOST="127.0.0.1",
                   MPLBACKEND="Agg", MP_API_KEY="")
        params = StdioServerParameters(command=sys.executable, args=["-B", "-m", "mason_mcp.server"],
                                       env=env, cwd=w)
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as client:
                await exercise(client, d)


if __name__ == "__main__":
    asyncio.run(main())
