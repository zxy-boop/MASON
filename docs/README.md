# MASON user manual

Describe an atomistic structure in natural language and inspect the result in the
workbench. OpenCode connects your language model to 39 MASON tools through the
Model Context Protocol (MCP). The tools build structures, analyze their geometry
and prepare views for inspection.

## 1. Install

Choose the package for your operating system from
[GitHub Releases](https://github.com/zxy-boop/MASON/releases/latest).
Each package includes Python, the MASON tools, OpenCode and the structure viewer.
You can connect a hosted model or use a local model through Ollama.

| Platform | Filename ending | Installation |
|---|---|---|
| macOS (Apple Silicon) | `-macos-arm64.dmg` | Open the disk image and drag **MASON.app** to Applications (or to any other folder). Start it from there, not from the mounted image. The app is not notarized: if macOS blocks the first launch, right-click → Open, or allow it under System Settings → Privacy & Security. |
| Windows 10/11 (x64) | `-windows-x64-setup.exe` | Run the installer and choose the installation folder (default `C:\Program Files\MASON`). It creates Start-menu entries (MASON, MASON --setup, README, Uninstall). |
| Windows, portable | `-windows-x64.zip` | Unzip into any folder and double-click **MASON.exe** (or **MASON.bat**). No installation, no registry entries. |
| Linux (x64) | `-linux-x64.tar.gz` | `tar xzf` the archive, then either run `./MASON` in place or `./install.sh [DIR]` to install to a folder of your choice (default `~/.local/opt/MASON`, adds a `MASON` command and a desktop entry). |

The workbench opens in English. You can describe structures in your preferred language.
On Linux, use a dedicated installation folder. The installer keeps the previous installation in a sibling folder on upgrade and refuses to replace unrelated files.
The bundled Linux runtime targets x86-64 systems with glibc 2.34 or newer. Configuration and data live in per-user folders:

| | macOS | Windows | Linux |
|---|---|---|---|
| Configuration, keys, logs | `~/Library/Application Support/MASON` | `%APPDATA%\MASON` | `~/.config/MASON` |
| Workspace (your structures) | chosen in the wizard, default `~/Documents/MASON` | chosen in the wizard, default `Documents\MASON` | chosen in the wizard, default `~/Documents/MASON` |

Change the workspace with `MASON --setup` or `MASON --workspace DIR`.

To uninstall MASON, delete the macOS app, run *Uninstall MASON* from the Windows
Start menu or run `uninstall.sh` on Linux. For the portable Windows package,
delete the extracted folder. Your configuration and workspace remain in place.

## 2. First run

The terminal opens a setup wizard. Select a provider by number or name, enter
an API key if the provider requires one and choose a model. The wizard masks the
key as you type. It sends a test request to the model and displays the reply.
To defer model setup, choose **Configure later in the web interface**.

Next, choose whether to enable online crystal searches and select a workspace
for your structures.

### Model providers

| # | Provider | Key variable | Suggested model IDs (you can also enter an ID) |
|---|---|---|---|
| 1 | OpenAI | `OPENAI_API_KEY` | gpt-5.6, gpt-6-astra, gpt-5.5, gpt-5.4, gpt-5.4-mini |
| 2 | Anthropic (Claude) | `ANTHROPIC_API_KEY` | claude-sonnet-5, claude-opus-5, claude-fable-5-1, claude-opus-4-8, claude-sonnet-4-6, claude-haiku-4-5 |
| 3 | Google (Gemini) | `GEMINI_API_KEY` | gemini-3.8-flash, gemini-3.7-flash, gemini-3.1-pro-preview, gemini-2.5-pro |
| 4 | xAI (Grok) | `XAI_API_KEY` | grok-4.6, grok-4.5, grok-4.3 |
| 5 | Mistral | `MISTRAL_API_KEY` | mistral-large-latest, mistral-medium-latest, mistral-small-latest |
| 6 | DeepSeek | `DEEPSEEK_API_KEY` | deepseek-flash, deepseek-v4-pro, deepseek-v4-flash |
| 7 | Alibaba Cloud (Qwen), China or international endpoint | `DASHSCOPE_API_KEY` | qwen3.8-max, qwen3.8-flash, qwen3.7-plus, qwen3.7-max |
| 8 | Moonshot AI (Kimi), China or international endpoint | `MOONSHOT_API_KEY` | kimi-k3, kimi-k2.6 |
| 9 | Zhipu AI (GLM), China or international endpoint | `ZHIPU_API_KEY` | glm-5.3, glm-5.3-flash, glm-5.2 |
| 10 | MiniMax, China or international endpoint | `MINIMAX_API_KEY` | MiniMax-M3, MiniMax-M2.7 |
| 11 | ByteDance Volcengine Ark (Doubao) | `ARK_API_KEY` | doubao-seed-2-1-pro, doubao-seed-2-1-turbo, deepseek-v4-pro |
| 12 | OpenRouter (many models with one key) | `OPENROUTER_API_KEY` | openai/gpt-5.6, anthropic/claude-sonnet-5, google/gemini-3.8-flash, x-ai/grok-4.6, deepseek/deepseek-v4-pro, qwen/qwen3.8-flash, moonshotai/kimi-k3, z-ai/glm-5.3 |
| 13 | Ollama (models running on this computer) | none | any model pulled with `ollama pull`; 27B parameters or more with a 64k context recommended |
| 14 | Configure later in the web interface | | |

### Database access and configuration

Only `search_materials` and `get_material` need a [Materials Project API key](https://next-materialsproject.org/api)
for online access. If you enter a key, the wizard checks it with a query.
Press Enter to skip this step when working with local structures.

MASON saves model settings in `opencode.json` and API keys in `secrets.json`
in the configuration folder listed above. At startup, it passes the keys to
the relevant services as environment variables. Keep `secrets.json` private.

Useful commands:

```
MASON --setup     choose the provider and model, enter the keys (each is tested with a real request)
MASON --test      send a test request to the configured model and to the Materials Project, print the answers
MASON --config    show the configuration file, the model, the endpoint, the masked keys and the ports of the last start
MASON --port 5000 preferred port for the workbench page (if a port is taken, the next free one is used and printed)
MASON --workspace DIR  use another folder for the structures
```

To check which model answered, compare the model name in the response from
`MASON --test` with the name below the conversation input box.

Example `opencode.json` for DeepSeek:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "model": "deepseek/deepseek-flash",
  "enabled_providers": ["deepseek"],
  "default_agent": "MASON",
  "provider": { "deepseek": { "models": { "deepseek-flash": { "name": "deepseek-flash" } } } },
  "agent": { "MASON": { "mode": "primary", "prompt": "...", "tools": { "bash": false, "write": false, "edit": false, "read": false } } },
  "mcp": {
    "structure": { "type": "local", "command": ["<bundle>/runtime/python/bin/python3", "-m", "mason_mcp.server"], "enabled": true }
  }
}
```

`secrets.json`:

```json
{ "env": { "DEEPSEEK_API_KEY": "sk-...", "MP_API_KEY": "..." } }
```

`model` is written as `<provider>/<model id>`; OpenCode recognizes the provider IDs
(`openai`, `anthropic`, `google`, `xai`, `mistral`, `deepseek`, `alibaba` / `alibaba-cn`, `moonshotai` /
`moonshotai-cn`, `zai` / `zhipuai`, `minimax` / `minimax-cn`, `volcengine`, `openrouter`) plus the local `ollama` entry.

## 3. Build and inspect a structure

The terminal displays the workbench URL and MASON opens it in your browser.
The default is **http://127.0.0.1:4096/workbench**. If that port is busy, use
the address printed in the terminal.

The conversation appears on the left and the structure viewer on the right.
The `examples/` folder in your workspace contains bulk Si, Pt, Cu, Ni and
3C-SiC, a MoS₂ monolayer and graphene.

Try these requests in order to build an adsorption model.

1. `From examples/pt_bulk.vasp, build a four-layer Pt(111) slab with 15 Å of vacuum. Fix the bottom two layers, save it as pt111_4l.vasp and show the structure.`
2. `Expand pt111_4l.vasp to a 3 × 3 surface cell and show the distinct adsorption sites.`
3. `Place CO on an fcc hollow site with C facing the surface, 2.0 Å above the top Pt layer. Keep 15 Å of vacuum, check the geometry and show the result.`

You can also analyze a crystal or construct an interface.

- `Read examples/si_bulk.vasp and identify its space group and inequivalent sites.`
- `Match examples/graphene.vasp to the (111) surface of examples/ni_bulk.vasp with strain below 3% and show the candidate interfaces.`

The agent uses MASON tools to write structure files to the workspace. Rendered
structures appear in the viewer, where you can also select atoms or compare
interface candidates. Choose **Settings → Save PNG** to save the current view.

See [PNG export](#png-export) for automated rendering and
[Modeling parameters and geometry checks](audit.md) for guidance on plane
counts, site numbering, surface terminations and interface matching.

## 4. Troubleshooting

| Symptom | What to check |
|---|---|
| The model returns 401 or 403 | Run `MASON --test`. Check the API key and whether it belongs to the selected regional endpoint. Use `MASON --setup` to change it. |
| A different model answers | Compare the model ID in `MASON --config` with the reply from `MASON --test`. Check that your provider offers that ID. |
| A request takes longer than expected | Check whether the agent is waiting for a model response, a tool result or a selection in the viewer. |
| A tool call times out | Large interface searches can exceed the default timeout of 120,000 ms. Increase `mcp.structure.timeout` in `opencode.json` and restart MASON. |
| The browser opens the wrong page or shows “Add project” | Open the full workbench URL printed in the terminal. MASON chooses another port if the default is busy. |
| The viewer is blank | Check the viewer address printed at startup. Use `MASON --config` to see the ports from the last run. |
| The Windows console closes | Start `MASON.bat` and read the last lines in the console to identify the service that failed. Local services bypass the system proxy. |
| MASON cannot write to the workspace | Choose a writable folder with `MASON --workspace DIR`. Avoid drive roots and Windows system or program folders. |
| Database access is unavailable | Run `MASON --setup` to enter a Materials Project key or set `SEED_MP_DB` to a local snapshot file. |
| Automated PNG export fails | Check that a local browser supports WebGL and follow the [PNG export instructions](#png-export). |

For other errors, check `logs/mason.log` in the configuration folder.

## 5. Tool list (39)

| Task | MCP tools |
|---|---|
| Reading and analysis (9) | `read_structure`, `list_inequivalent_sites`, `validate_geometry`, `analyze_symmetry`, `interpolate_structures`, `convert_structure`, `render_structure`, `search_materials`, `get_material` |
| Bulk structures and molecules (7) | `make_supercell`, `make_vacancy`, `make_molecule`, `substitute_atom`, `make_interstitial`, `make_stacking_fault`, `make_grain_boundary` |
| Surfaces and low-dimensional structures (15) | `make_nanoribbon`, `make_nanotube`, `list_twist_pairs`, `make_twisted_bilayer`, `list_twist_matches`, `make_twisted_bilayer_zsl`, `make_stacking`, `generate_slab`, `cap_slab_bottom`, `set_selective_dynamics`, `add_vacuum`, `list_adsorption_sites`, `add_adsorbate`, `passivate_surface`, `reconstruct_surface` |
| Interfaces and stacking (4) | `list_interface_matches`, `make_interface`, `add_solvent`, `stack_structures` |
| Interactive selection (4) | `read_twist_selection`, `select_atoms`, `read_atom_selection`, `read_interface_selection` |

## 6. Run from source

Use Python 3.10 or later. For the workbench, make `opencode` available on
`PATH` or point `MASON_HOME` to the package folder containing `runtime/`.
From the repository root, run the following commands.

```bash
python -m pip install .
python launcher/mason.py
```

For a different MCP client, install the package and configure the client to
start `mason-mcp` from that Python environment as a local stdio server.

## 7. Building MASON.exe on Windows

`MASON.bat` works by double-click. For a single `MASON.exe` with the same behaviour, run once in PowerShell on Windows:

```powershell
cd <unpacked folder>\build\windows
.\make_exe.ps1
```

The script installs PyInstaller into the bundled Python and builds `launcher\mason_exe_stub.py` into `MASON.exe`
in the bundle root. The GitHub Actions workflow `.github/workflows/windows.yml` assembles and tests the Windows
bundle and builds the same executable automatically.

## 8. Security notes

The workbench and viewer listen on `127.0.0.1`. If you choose a hosted model,
the agent sends requests to that provider. Online crystal searches use the
Materials Project API. Keep API keys out of shared files and screenshots.
The macOS app and the Windows executable are not code-signed; both operating systems therefore ask for
confirmation on the first launch.

## PNG export

Rotate or zoom in the interactive viewer, then choose **Settings → Save PNG**.
This saves the current canvas, including the cell and any labels. The controls stay out of the image.

For a publication-style image, use `render_structure` with `fmt="png"`. The tool draws the
specified atoms on white with parallel projection and no cell box, at 1600 × 960 pixels.
The PNG and interactive views share 3Dmol.js, the Jmol colors and the ball-and-stick style.
The default PNG rotation is `-30z,-86x` (a near-side view). Use an empty rotation for a top view.
Use `repeat=[2,2,1]` to show more cells. These settings leave the input structure unchanged.
The default `bond_tolerance` is 1.10. For CO on Pt(111), set `bond_tolerance=1.25`
to show C–Pt contacts. The viewer draws connections using a distance cutoff.
It does not calculate bond orders.

Automated export runs a local Chrome, Edge or Chromium browser in headless mode with WebGL.
Set `MASON_BROWSER` to the browser executable if it is outside the usual locations.
On a server without a browser, open the HTML view on your desktop and use **Save PNG**.
