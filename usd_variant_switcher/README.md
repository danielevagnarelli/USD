# USD Variant Switcher

A desktop tool for inspecting and editing **variant sets** in any OpenUSD file. Open a `.usd` / `.usda` / `.usdc` / `.usdz` file, browse every variant set it contains, switch selections from dropdowns, see exactly what each variant changes, and save the result back to disk.

Built with Python, PySide6 (Qt), and the OpenUSD Python API.

![USD Variant Switcher interface](docs/screenshot.png)

## What it does

USD variant sets let a single asset carry multiple switchable configurations — a prop in several colors, a model at several detail levels, a rig in several poses. This tool makes those variants visible and editable without writing code or opening a heavyweight DCC application:

- **Discovers variant sets generically.** It traverses the stage and queries the USD API rather than parsing file text, so it works on binary `.usdc`, composed stages, and references — not just hand-written `.usda`.
- **Shows what each variant actually changes.** For any variant set, the tool flips through every option and diffs the resulting state across the owning prim and all its descendants, reporting precisely which properties differ. It detects both attribute changes (a light's color, a mesh's radius) and relationship changes (material bindings), and it finds changes anywhere in the subtree — not only on the prim that owns the variant set.
- **Edits and saves.** Change a selection from a dropdown and write it back to the file.

## Why the "what changes" view matters

Most variant tooling shows you a rendered preview. This tool takes a different, more analytical angle: instead of showing what a variant *looks like*, it shows what a variant *authors*. For a technical user — a pipeline TD debugging why a variant isn't behaving, or someone auditing an unfamiliar asset — "this option binds material X and sets light color Y on these two prims" is often more useful than a thumbnail. It surfaces the actual composed opinions behind each variant.

## Architecture

The project deliberately separates USD logic from UI logic:

- **`src/usd_inspector.py`** — pure OpenUSD logic. Opening stages, discovering variant sets, diffing variant effects, setting selections, saving. It imports nothing from Qt and is fully testable from the command line.
- **`src/app.py`** — the only module that knows about Qt. It builds the window and wires user actions (button clicks, dropdown changes) to the inspector functions.
- **`main.py`** — entry point.

This separation means the USD logic can be tested, scripted, or reused independently of the interface, and the interface could be replaced (web, CLI, DCC plugin) without touching the USD code.

### Inspecting from the command line

Because the logic layer is UI-agnostic, you can inspect a file without launching the GUI:

```
python src/usd_inspector.py samples/multi_variant.usda
```

This prints every variant set found and a breakdown of what each option changes.

## Installation

Requires Python 3.10+.

```
git clone https://github.com/danielevagnarelli/usd-variant-switcher.git
cd usd-variant-switcher
pip install -r requirements.txt
```

## Usage

From the project root:

```
python main.py
```

Then click **Open USD…**, choose a file, and use the dropdowns. The right-hand panel updates live to show what the current variant set changes, with the active option marked. Click **Save** to write selections back to the file.

### Sample files

The repository includes self-contained sample files (no external dependencies) for trying the tool immediately. Regenerate them with:

```
python samples/generate_samples.py
```

- `samples/simple_shape.usda` — one prim, one variant set (the minimal case)
- `samples/multi_variant.usda` — multiple prims and multiple variant sets, including two sets on a single prim (exercises the generic discovery)

## Project structure

```
usd-variant-switcher/
├── main.py                  Entry point
├── README.md
├── LICENSE
├── requirements.txt
├── src/
│   ├── usd_inspector.py     Pure USD logic (UI-agnostic, CLI-testable)
│   ├── app.py               PySide6 user interface
│   └── widgets/             Reserved for custom UI components
└── samples/
    ├── generate_samples.py  Generates the self-contained test files
    ├── simple_shape.usda    (generated)
    └── multi_variant.usda   (generated)
```

## Limitations and future work

- **No 3D preview.** The tool reports what each variant changes as data rather than rendering it. Rendering a USD stage requires a Hydra render delegate, which is not included in the lightweight `usd-core` distribution this tool targets, in order to keep it a true clone-and-run project with no heavy dependencies. The architecture isolates this cleanly: a `renderer` module wrapping a Hydra renderer (or `usdrecord`) could add a rendered preview without changing the logic layer or the UI wiring.
- **Single-layer save.** Selections are written to the file's root layer. Layer-aware editing (choosing which layer receives the opinion) would be a natural extension.

## License

Released under the MIT License. See `LICENSE` for details.

## Author

Built by [Daniele Vagnarelli](https://www.linkedin.com/in/vagna).
