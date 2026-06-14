"""
generate_samples.py

Creates self-contained sample USD files for testing the variant switcher.
"Self-contained" means no external sublayers or references — these files
open correctly on any machine, unlike assets tied to a specific project.

Run from the project root:
    python samples/generate_samples.py

Produces:
    samples/simple_shape.usda   one prim, one variant set (the minimal case)
    samples/multi_variant.usda  multiple prims and variant sets (generic test)
"""

import os
from pxr import Usd, UsdGeom, Gf

SAMPLES_DIR = os.path.dirname(os.path.abspath(__file__))


def build_simple_shape():
    """
    One cube with a single 'Size' variant set: small / medium / large.
    The minimal case — one prim, one variant set.
    """
    path = os.path.join(SAMPLES_DIR, "simple_shape.usda")
    stage = Usd.Stage.CreateNew(path)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)

    cube = UsdGeom.Cube.Define(stage, "/Shape")
    stage.SetDefaultPrim(cube.GetPrim())

    # Add a variant set that changes the cube's size.
    vset = cube.GetPrim().GetVariantSets().AddVariantSet("Size")
    for name, size in [("small", 1.0), ("medium", 2.0), ("large", 4.0)]:
        vset.AddVariant(name)
        vset.SetVariantSelection(name)
        with vset.GetVariantEditContext():
            cube.CreateSizeAttr(size)

    vset.SetVariantSelection("medium")
    stage.GetRootLayer().Save()
    print(f"Wrote {path}")


def build_multi_variant():
    """
    Two prims with three variant sets total:
      - /Ball  has TWO variant sets: 'Color' and 'Detail'
      - /Box   has ONE variant set:  'Size'
    This proves the inspector finds multiple sets across multiple prims,
    including more than one set on a single prim.
    """
    path = os.path.join(SAMPLES_DIR, "multi_variant.usda")
    stage = Usd.Stage.CreateNew(path)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)

    world = UsdGeom.Xform.Define(stage, "/World")
    stage.SetDefaultPrim(world.GetPrim())

    # --- Ball: a sphere with two independent variant sets ---
    ball = UsdGeom.Sphere.Define(stage, "/World/Ball")
    ball.AddTranslateOp().Set(Gf.Vec3f(-3, 0, 0))
    ball_prim = ball.GetPrim()

    # Variant set 1: Color (changes display color)
    color_vset = ball_prim.GetVariantSets().AddVariantSet("Color")
    for name, rgb in [
        ("red",   Gf.Vec3f(0.9, 0.1, 0.1)),
        ("green", Gf.Vec3f(0.1, 0.9, 0.1)),
        ("blue",  Gf.Vec3f(0.1, 0.1, 0.9)),
    ]:
        color_vset.AddVariant(name)
        color_vset.SetVariantSelection(name)
        with color_vset.GetVariantEditContext():
            ball.CreateDisplayColorAttr([rgb])
    color_vset.SetVariantSelection("red")

    # Variant set 2: Detail (changes tessellation via radius as a stand-in)
    detail_vset = ball_prim.GetVariantSets().AddVariantSet("Detail")
    for name, radius in [("low", 1.0), ("high", 1.5)]:
        detail_vset.AddVariant(name)
        detail_vset.SetVariantSelection(name)
        with detail_vset.GetVariantEditContext():
            ball.CreateRadiusAttr(radius)
    detail_vset.SetVariantSelection("low")

    # --- Box: a cube with a single Size variant set ---
    box = UsdGeom.Cube.Define(stage, "/World/Box")
    box.AddTranslateOp().Set(Gf.Vec3f(3, 0, 0))
    box_prim = box.GetPrim()

    size_vset = box_prim.GetVariantSets().AddVariantSet("Size")
    for name, size in [("small", 1.0), ("big", 3.0)]:
        size_vset.AddVariant(name)
        size_vset.SetVariantSelection(name)
        with size_vset.GetVariantEditContext():
            box.CreateSizeAttr(size)
    size_vset.SetVariantSelection("small")

    stage.GetRootLayer().Save()
    print(f"Wrote {path}")


if __name__ == "__main__":
    build_simple_shape()
    build_multi_variant()
    print("Done.")