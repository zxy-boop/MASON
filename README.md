# MASON — Materials Atomistic Structure builder Operated in Natural language

MASON lets you build and inspect atomistic structures for first-principles calculations
by describing what you need in natural language. A language-model agent uses the
Model Context Protocol (MCP) to call 39 deterministic tools for structure construction,
analysis and visualization.

For example, try this request with the sample Pt structure in the workbench.

> From `examples/pt_bulk.vasp`, build a four-layer Pt(111) slab with 15 Å of vacuum.
> Fix the bottom two layers, check the geometry and show the structure.

You can inspect the slab in the viewer next to the conversation and ask the agent
to modify it. MASON saves the structure files in your workspace.

## Download and setup

Choose a package from [GitHub Releases](https://github.com/zxy-boop/MASON/releases/latest).
Each package includes the MASON tools, a Python runtime, OpenCode and the structure viewer.

| Platform | Package |
|---|---|
| macOS (Apple Silicon) | Disk image (`.dmg`) |
| Windows 10/11 (x64) | Installer (`.exe`) or portable archive (`.zip`) |
| Linux (x64) | Compressed archive (`.tar.gz`) |

Open MASON, connect a language model and choose a workspace. A Materials Project
API key is optional and only needed for online crystal searches and downloads.
To verify a download, compare its SHA-256 checksum with the entry in `SHA256SUMS.txt`.

## What you can do

| Task | Examples |
|---|---|
| Read and analyze structures | Convert formats, identify inequivalent sites, determine space groups and check geometry. |
| Build crystals and molecules | Create supercells, molecules, point defects, stacking faults and grain boundaries. |
| Model surfaces and adsorption | Cut slabs, set the vacuum thickness, fix atomic layers, passivate a surface and place adsorbates. |
| Construct low-dimensional structures | Build nanoribbons, nanotubes, twisted bilayers and other layered structures. |
| Match interfaces | Compare candidate supercells by strain and atom count, then select a match and build the interface. |

Use the interactive viewer to select atoms, rotate a structure or save the current
view with **Settings → Save PNG**. For automated [PNG export](docs/README.md#png-export),
MASON uses a local installation of Chrome, Edge or Chromium with WebGL.

## Documentation

- [User manual](docs/README.md) covers installation, model setup, example requests, the tool list and troubleshooting.
- [Getting started](docs/tutorial.html) walks through three requests using the sample structures. Open the HTML file in a browser.
- [Modeling parameters and geometry checks](docs/audit.md) explains layer counts, site numbering, interface selection and validation.
- [Structure-building benchmark](benchmarks/) provides the full prompts, input structures, evaluation criteria and validation scripts for the three tasks in Section 4.2.

## Run from source

From the repository root, use Python 3.10 or later to install the toolkit.

```bash
python -m pip install .
```

To launch the workbench, make `opencode` available on your `PATH` or set
`MASON_HOME` to the package directory containing `runtime/`. Then run
`python launcher/mason.py`.

To use the tools with another MCP client, set its local server command to
`mason-mcp` from the same Python environment.

## Citation

If you use MASON in your research, please cite the software using the metadata in
[CITATION.cff](CITATION.cff).

## License

MASON is available under the [MIT License](LICENSE).
