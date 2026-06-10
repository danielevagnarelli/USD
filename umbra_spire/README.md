# Umbra Spire

A procedurally generated necromancer's chamber, authored entirely in Python using Pixar's OpenUSD. Every piece of geometry, every material, every light, and the full scene assembly is produced by code — there is no manual modeling, no DCC sculpting, and no hand-placed props. The project is a study in building a small but complete USD asset pipeline from first principles.

![Umbra Spire — necromancer chamber](renders/tower.png)

## Overview

Umbra Spire is a dark stone chamber containing a central cast-iron cauldron of glowing brew, surrounded by four "soul lanterns" — caged glass lanterns each holding a differently colored spirit. The scene is intentionally moody: near-black surroundings punctuated by pools of colored emissive light.

The visual design is deliberately simple. The goal of this project was **not** to produce film-quality hero assets — a dedicated 3D artist working in a sculpting and modeling package would produce far more refined and detailed props. The goal here is to demonstrate command of the **technical** side of a USD pipeline: procedural geometry generation, composition, referencing, variants, material binding scope, and lighting, all driven from Python and assembled non-destructively.

## Building the scene

From the project root, run the build pipeline:

```
python build.py
```

This regenerates the two assets and then the assembled room, in dependency order. Useful flags:

```
python build.py --only cauldron   # rebuild only scripts matching a keyword
python build.py --dry-run         # preview the build queue without executing
```

Once the build completes, open the assembled scene:

```
assembly/room.usda
```

This is the top of the composition chain — opening it pulls in the freshly generated lantern and cauldron assets, places them, and applies the lighting.

### Rendering note

The scene is designed to be viewed with **path tracing**. The soul lanterns rely on light transmitting through their transparent glass panels, which is only resolved by a path-traced renderer. When `room.usda` first opens in NVIDIA Omniverse it defaults to RTX Real-Time mode, in which the glass appears to block the lantern light. Switch the viewport to **RTX Interactive (path tracing)** and allow it to converge to see the intended result — colored light streaming through the panels and bouncing across the stone surfaces. The hero render above was captured this way.

## What this project demonstrates

This is the part that matters. The scene is a vehicle for exercising a broad set of OpenUSD capabilities:

### Procedural geometry from scratch

No primitives were placed by hand beyond simple building blocks. Custom polygonal meshes are generated mathematically:

- **Hexagonal lantern cage** — vertex rings computed with trigonometry, connected into quad faces with correct winding and modulo wrap-around to close the loop.
- **Inset glass panels** — each panel's four corners derived from the cage face geometry, pushed inward along a computed per-face surface normal.
- **Extruded metal bars** — each lantern face is framed by four box-section bars (top, bottom, left, right), generated as eight-vertex extruded meshes aligned to the cage edges.
- **Cauldron body** — a lathed bowl profile built from stacked vertex rings whose radius follows a sine curve, producing the characteristic bulging silhouette, closed at the base with a triangle fan.
- **Ring rim** — a true annular mesh (four concentric vertex rings: inner/outer × top/bottom) so the cauldron has a real opening rather than a capped disc.
- **Tripod legs** — oriented along arbitrary direction vectors using `Gf.Rotation` to align each cylinder's local axis to the leg direction, avoiding per-leg special-casing and Euler-angle ambiguity.

### Parametric design

Every asset is fully parametric. Dimensions, subdivision counts, wall thicknesses, splay angles, and intensities are defined once at the top of each generator and propagate through derived values. Changing a single parameter (for example the number of cage sides, or the room scale) cascades correctly through the entire asset — the same philosophy a procedural tool like Houdini encourages.

### Material authoring with UsdShade

Materials are authored programmatically using `UsdPreviewSurface` shaders — metal, glass with transparency and index of refraction, and emissive soul/brew materials. Shaders are wired into materials via surface output connections and bound to geometry using the `MaterialBindingAPI`.

### Variant sets

Each soul lantern carries a `GlowColor` variant set offering green, purple, blue, and red states. Critically, the variant set is authored on a parent transform that encloses both the glowing orb mesh and its light source, so that switching the variant changes the bound emissive material **and** the colored light simultaneously. Variant selection is then driven per-instance from the assembly layer, so the same lantern asset appears in four different colors without duplicating any geometry.

### Composition and referencing

The scene is assembled non-destructively. Individual assets live in their own USD files and are pulled into the room via references, then positioned and scaled with transform overrides in the assembly layer. This mirrors a real studio workflow in which modeling, look development, and layout are separate concerns composed together rather than baked into one monolithic file.

### Self-contained asset scoping

A key lesson encoded in the project: a referenced asset's material bindings must resolve **within the asset's own namespace**. An early iteration bound geometry to materials in an external shared scope; once referenced into the room, those bindings fell outside the reference scope and were silently dropped, leaving assets unlit. The fix — and the correct pattern — was to make each asset fully self-contained, defining its materials under its own root prim so that bindings remap correctly through the reference. This is exactly the kind of composition-arc subtlety that distinguishes working USD knowledge from textbook familiarity.

### Lighting

The scene uses `UsdLux` lights: a dim `DomeLight` for ambient fill and a `SphereLight` inside each lantern for the soul glow. Shadow casting is disabled on the lantern lights via the `ShadowAPI` so that the emitted light passes through the caged glass rather than being trapped inside the lantern geometry. The final frames are rendered with path tracing, which resolves the light transmission through the transparent panels and the colored bounce light across the stone surfaces.

### Build pipeline

A master `build.py` script orchestrates the whole project. It runs each generator in dependency order (materials and assets before assembly), reports per-script success or failure with timing, supports a `--only` flag for targeted rebuilds and a `--dry-run` flag for previewing the queue, and exits with a non-zero status on failure. Editing any single asset and re-running the build regenerates the entire scene deterministically.

## Project structure

```
umbra_spire/
├── build.py                      Master build pipeline
├── README.md
├── assembly/
│   ├── project_root.usda         Stage metadata (units, up axis) inherited project-wide
│   └── room.usda                 Final assembled scene (generated)
├── assets/
│   └── props/
│       ├── soul_lantern.usda     Generated lantern asset
│       └── cauldron.usda         Generated cauldron asset
├── scripts/
│   ├── generators/
│   │   ├── lantern.py            Soul lantern generator
│   │   └── cauldron.py           Cauldron generator
│   ├── assembly/
│   │   └── room.py               Scene assembly: references, layout, lighting
│   └── utils/
│       └── cage_utils.py         Shared vertex-ring helper
└── renders/
    └── tower.png                 Final path-traced render
```

## Technical stack

- **OpenUSD** (`usd-core`) — scene description, geometry, shading, lighting, composition
- **Python 3.11** — all geometry and scene generation
- **NVIDIA Omniverse** — viewport, path-traced rendering, variant inspection

## USD concepts exercised

- Stage creation and sublayer composition
- Stage metadata inheritance via a shared root layer (`metersPerUnit`, `upAxis`)
- Custom `UsdGeom.Mesh` authoring — points, face-vertex counts, face-vertex indices, subdivision scheme
- Transform ops and matrix transforms (`AddTranslateOp`, `AddScaleOp`, `AddTransformOp`, `Gf.Rotation`)
- `UsdShade` materials, `UsdPreviewSurface` shaders, surface output connections
- `MaterialBindingAPI` binding and reference-scope resolution
- Variant sets and variant edit contexts
- References and transform overrides for non-destructive assembly
- `UsdLux` sphere and dome lights, `ShadowAPI`

## Notes on scope

The props are intentionally low-fidelity. This project prioritizes pipeline and composition technique over modeling craftsmanship; a production scene would source refined assets from dedicated modeling and look-development artists and focus the technical effort on assembly, instancing, and layering. The structure here is built to accommodate exactly that — assets are isolated, self-contained, and referenced, so swapping a procedural placeholder for an artist-authored asset requires no change to the assembly logic.

## License

Released under the MIT License. See `LICENSE` for details.

## Author

Built by [Daniele Vagnarelli](https://www.linkedin.com/in/vagna).