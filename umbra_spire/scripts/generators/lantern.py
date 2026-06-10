from pxr import Usd, UsdGeom, UsdShade, UsdLux, Gf, Sdf
import os, math, sys
# Add scripts/ to the path so Python can find utils/
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from utils.cage_utils import get_cage_verts

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
MATERIALS_PATH = os.path.join(PROJECT_ROOT, "materials/materials.usda")

# =============================================================================
# PROJECT SETTINGS
# =============================================================================

PROJECT_ROOT_PATH = os.path.join(PROJECT_ROOT, "assembly/project_root.usda")

# =============================================================================
# OUTPUT
# =============================================================================

OUTPUT_PATH = os.path.join(PROJECT_ROOT, "assets/props/soul_lantern.usda")

# =============================================================================
# LANTERN PARAMETERS
# =============================================================================

BASE_HEIGHT         = 4.0
BASE_RADIUS         = 6.0
BASE_THICKNESS      = 0.8

CAGE_HEIGHT         = 28.0
CAGE_RADIUS         = 5.0
CAGE_SIDES          = 6
CAGE_BAR_THICKNESS  = 0.4

PANEL_INSET         = 0.0

CAP_HEIGHT          = 5.0
CAP_RADIUS          = 5.7
CAP_SIDES           = CAGE_SIDES

GLOW_RADIUS         = 1.8
GLOW_HEIGHT_OFFSET  = 0.5
GLOW_INTENSITY      = 80000.0

# =============================================================================
# DERIVED VALUES
# =============================================================================

TOTAL_HEIGHT = BASE_HEIGHT + CAGE_HEIGHT + CAP_HEIGHT
CAGE_CENTER_Y = BASE_HEIGHT + (CAGE_HEIGHT / 2.0)
CAGE_TOP_Y = BASE_HEIGHT + CAGE_HEIGHT


def create_stage():
    stage = Usd.Stage.CreateNew(OUTPUT_PATH)
    stage.GetRootLayer().subLayerPaths.append(PROJECT_ROOT_PATH)
    # stage.GetRootLayer().subLayerPaths.append(MATERIALS_PATH)
    root = UsdGeom.Xform.Define(stage, Sdf.Path("/SoulLantern"))
    stage.SetDefaultPrim(root.GetPrim())
    stage.Save()
    return stage


def build_base(stage):
    lantern_base = UsdGeom.Cylinder.Define(stage, Sdf.Path("/SoulLantern/Base"))
    lantern_base.CreateRadiusAttr(BASE_RADIUS)
    lantern_base.CreateHeightAttr(BASE_HEIGHT)
    lantern_base.CreateAxisAttr("Y")
    lantern_base.AddTranslateOp().Set(Gf.Vec3f(0, BASE_HEIGHT / 2.0, 0))


def build_panels(stage):
    bottom_verts, top_verts = get_cage_verts(CAGE_SIDES, CAGE_RADIUS, BASE_HEIGHT, CAGE_TOP_Y)
    for i in range(CAGE_SIDES):
        next_i = (i + 1) % CAGE_SIDES
        bx_curr, by_curr, bz_curr = bottom_verts[i]
        bx_next, by_next, bz_next = bottom_verts[next_i]
        tx_curr, ty_curr, tz_curr = top_verts[i]
        tx_next, ty_next, tz_next = top_verts[next_i]
        mid_x = (bx_curr + bx_next) / 2.0
        mid_z = (bz_curr + bz_next) / 2.0
        length = math.sqrt(mid_x**2 + mid_z**2)
        normal_x = mid_x / length
        normal_z = mid_z / length
        inset_x = -normal_x * PANEL_INSET
        inset_z = -normal_z * PANEL_INSET
        shrink = PANEL_INSET * 2.0
        p0 = (bx_curr + (mid_x - bx_curr) * shrink / CAGE_RADIUS + inset_x, BASE_HEIGHT + PANEL_INSET, bz_curr + (mid_z - bz_curr) * shrink / CAGE_RADIUS + inset_z)
        p1 = (bx_next + (mid_x - bx_next) * shrink / CAGE_RADIUS + inset_x, BASE_HEIGHT + PANEL_INSET, bz_next + (mid_z - bz_next) * shrink / CAGE_RADIUS + inset_z)
        p2 = (tx_next + (mid_x - tx_next) * shrink / CAGE_RADIUS + inset_x, CAGE_TOP_Y - PANEL_INSET, tz_next + (mid_z - tz_next) * shrink / CAGE_RADIUS + inset_z)
        p3 = (tx_curr + (mid_x - tx_curr) * shrink / CAGE_RADIUS + inset_x, CAGE_TOP_Y - PANEL_INSET, tz_curr + (mid_z - tz_curr) * shrink / CAGE_RADIUS + inset_z)
        panel_path = Sdf.Path(f"/SoulLantern/Panels/Panel_{i}")
        panel_mesh = UsdGeom.Mesh.Define(stage, panel_path)
        panel_mesh.CreatePointsAttr([
            Gf.Vec3f(p0[0], p0[1], p0[2]),
            Gf.Vec3f(p1[0], p1[1], p1[2]),
            Gf.Vec3f(p2[0], p2[1], p2[2]),
            Gf.Vec3f(p3[0], p3[1], p3[2]),
        ])
        panel_mesh.CreateFaceVertexCountsAttr([4])
        panel_mesh.CreateFaceVertexIndicesAttr([0, 1, 2, 3])
        panel_mesh.CreateSubdivisionSchemeAttr("none")


def build_bars(stage):
    bottom_verts, top_verts = get_cage_verts(CAGE_SIDES, CAGE_RADIUS, BASE_HEIGHT, CAGE_TOP_Y)
    for i in range(CAGE_SIDES):
        next_i = (i + 1) % CAGE_SIDES
        bx_curr, by_curr, bz_curr = bottom_verts[i]
        bx_next, by_next, bz_next = bottom_verts[next_i]
        tx_curr, ty_curr, tz_curr = top_verts[i]
        tx_next, ty_next, tz_next = top_verts[next_i]
        mid_x = (bx_curr + bx_next) / 2.0
        mid_z = (bz_curr + bz_next) / 2.0
        length = math.sqrt(mid_x**2 + mid_z**2)
        normal_x = mid_x / length
        normal_z = mid_z / length
        inset_x = -normal_x * PANEL_INSET
        inset_z = -normal_z * PANEL_INSET
        shrink = PANEL_INSET * 2.0
        p0 = (bx_curr + (mid_x - bx_curr) * shrink / CAGE_RADIUS + inset_x, BASE_HEIGHT + PANEL_INSET, bz_curr + (mid_z - bz_curr) * shrink / CAGE_RADIUS + inset_z)
        p1 = (bx_next + (mid_x - bx_next) * shrink / CAGE_RADIUS + inset_x, BASE_HEIGHT + PANEL_INSET, bz_next + (mid_z - bz_next) * shrink / CAGE_RADIUS + inset_z)
        p2 = (tx_next + (mid_x - tx_next) * shrink / CAGE_RADIUS + inset_x, CAGE_TOP_Y - PANEL_INSET, tz_next + (mid_z - tz_next) * shrink / CAGE_RADIUS + inset_z)
        p3 = (tx_curr + (mid_x - tx_curr) * shrink / CAGE_RADIUS + inset_x, CAGE_TOP_Y - PANEL_INSET, tz_curr + (mid_z - tz_curr) * shrink / CAGE_RADIUS + inset_z)
        ex = normal_x * CAGE_BAR_THICKNESS
        ez = normal_z * CAGE_BAR_THICKNESS

        ti0 = (p3[0], p3[1], p3[2])
        ti1 = (p2[0], p2[1], p2[2])
        ti2 = (p2[0], p2[1] - CAGE_BAR_THICKNESS, p2[2])
        ti3 = (p3[0], p3[1] - CAGE_BAR_THICKNESS, p3[2])
        to0 = (ti0[0] + ex, ti0[1], ti0[2] + ez)
        to1 = (ti1[0] + ex, ti1[1], ti1[2] + ez)
        to2 = (ti2[0] + ex, ti2[1], ti2[2] + ez)
        to3 = (ti3[0] + ex, ti3[1], ti3[2] + ez)
        top_bar_verts = [ti0, ti1, ti2, ti3, to0, to1, to2, to3]
        top_bar = UsdGeom.Mesh.Define(stage, Sdf.Path(f"/SoulLantern/Bars/TopBar_{i}"))
        top_bar.CreatePointsAttr([Gf.Vec3f(v[0], v[1], v[2]) for v in top_bar_verts])
        top_bar.CreateFaceVertexCountsAttr([4, 4, 4, 4, 4, 4])
        top_bar.CreateFaceVertexIndicesAttr([0,1,2,3, 4,5,6,7, 0,4,5,1, 3,2,6,7, 0,3,7,4, 1,2,6,5])
        top_bar.CreateSubdivisionSchemeAttr("none")

        bi0 = (p0[0], p0[1] + CAGE_BAR_THICKNESS, p0[2])
        bi1 = (p1[0], p1[1] + CAGE_BAR_THICKNESS, p1[2])
        bi2 = (p1[0], p1[1], p1[2])
        bi3 = (p0[0], p0[1], p0[2])
        bo0 = (bi0[0] + ex, bi0[1], bi0[2] + ez)
        bo1 = (bi1[0] + ex, bi1[1], bi1[2] + ez)
        bo2 = (bi2[0] + ex, bi2[1], bi2[2] + ez)
        bo3 = (bi3[0] + ex, bi3[1], bi3[2] + ez)
        bot_bar_verts = [bi0, bi1, bi2, bi3, bo0, bo1, bo2, bo3]
        bot_bar = UsdGeom.Mesh.Define(stage, Sdf.Path(f"/SoulLantern/Bars/BottomBar_{i}"))
        bot_bar.CreatePointsAttr([Gf.Vec3f(v[0], v[1], v[2]) for v in bot_bar_verts])
        bot_bar.CreateFaceVertexCountsAttr([4, 4, 4, 4, 4, 4])
        bot_bar.CreateFaceVertexIndicesAttr([0,1,2,3, 4,5,6,7, 0,4,5,1, 3,2,6,7, 0,3,7,4, 1,2,6,5])
        bot_bar.CreateSubdivisionSchemeAttr("none")

        li0 = (p0[0], p0[1], p0[2])
        li1 = (p0[0], p3[1], p0[2])
        li2 = (p0[0] + (mid_x - p0[0]) * CAGE_BAR_THICKNESS / CAGE_RADIUS, p3[1], p0[2] + (mid_z - p0[2]) * CAGE_BAR_THICKNESS / CAGE_RADIUS)
        li3 = (p0[0] + (mid_x - p0[0]) * CAGE_BAR_THICKNESS / CAGE_RADIUS, p0[1], p0[2] + (mid_z - p0[2]) * CAGE_BAR_THICKNESS / CAGE_RADIUS)
        lo0 = (li0[0] + ex, li0[1], li0[2] + ez)
        lo1 = (li1[0] + ex, li1[1], li1[2] + ez)
        lo2 = (li2[0] + ex, li2[1], li2[2] + ez)
        lo3 = (li3[0] + ex, li3[1], li3[2] + ez)
        left_bar_verts = [li0, li1, li2, li3, lo0, lo1, lo2, lo3]
        left_bar = UsdGeom.Mesh.Define(stage, Sdf.Path(f"/SoulLantern/Bars/LeftBar_{i}"))
        left_bar.CreatePointsAttr([Gf.Vec3f(v[0], v[1], v[2]) for v in left_bar_verts])
        left_bar.CreateFaceVertexCountsAttr([4, 4, 4, 4, 4, 4])
        left_bar.CreateFaceVertexIndicesAttr([0,1,2,3, 4,5,6,7, 0,4,5,1, 3,2,6,7, 0,3,7,4, 1,2,6,5])
        left_bar.CreateSubdivisionSchemeAttr("none")

        ri0 = (p1[0], p1[1], p1[2])
        ri1 = (p1[0], p2[1], p1[2])
        ri2 = (p1[0] + (mid_x - p1[0]) * CAGE_BAR_THICKNESS / CAGE_RADIUS, p2[1], p1[2] + (mid_z - p1[2]) * CAGE_BAR_THICKNESS / CAGE_RADIUS)
        ri3 = (p1[0] + (mid_x - p1[0]) * CAGE_BAR_THICKNESS / CAGE_RADIUS, p1[1], p1[2] + (mid_z - p1[2]) * CAGE_BAR_THICKNESS / CAGE_RADIUS)
        ro0 = (ri0[0] + ex, ri0[1], ri0[2] + ez)
        ro1 = (ri1[0] + ex, ri1[1], ri1[2] + ez)
        ro2 = (ri2[0] + ex, ri2[1], ri2[2] + ez)
        ro3 = (ri3[0] + ex, ri3[1], ri3[2] + ez)
        right_bar_verts = [ri0, ri1, ri2, ri3, ro0, ro1, ro2, ro3]
        right_bar = UsdGeom.Mesh.Define(stage, Sdf.Path(f"/SoulLantern/Bars/RightBar_{i}"))
        right_bar.CreatePointsAttr([Gf.Vec3f(v[0], v[1], v[2]) for v in right_bar_verts])
        right_bar.CreateFaceVertexCountsAttr([4, 4, 4, 4, 4, 4])
        right_bar.CreateFaceVertexIndicesAttr([0,1,2,3, 4,5,6,7, 0,4,5,1, 3,2,6,7, 0,3,7,4, 1,2,6,5])
        right_bar.CreateSubdivisionSchemeAttr("none")


def build_cap(stage):
    lantern_cap = UsdGeom.Cone.Define(stage, Sdf.Path("/SoulLantern/Cap"))
    lantern_cap.CreateHeightAttr(CAP_HEIGHT)
    lantern_cap.CreateRadiusAttr(CAP_RADIUS)
    lantern_cap.CreateAxisAttr("Y")
    lantern_cap.AddTranslateOp().Set(Gf.Vec3f(0, CAGE_TOP_Y + CAP_HEIGHT / 2.0, 0))


def build_glow(stage):
    
    # Create a parent Xform to hold both orb and light
    # The variant set lives here so it can change BOTH children
    glow_group = UsdGeom.Xform.Define(stage, Sdf.Path("/SoulLantern/Glow"))
    glow_group_prim = glow_group.GetPrim()
    
    # Create the orb geometry
    glow = UsdGeom.Sphere.Define(stage, Sdf.Path("/SoulLantern/Glow/GlowOrb"))
    glow.CreateRadiusAttr(GLOW_RADIUS)
    glow.AddTranslateOp().Set(Gf.Vec3f(0, CAGE_CENTER_Y + GLOW_HEIGHT_OFFSET, 0))
    
    # Create the sphere light
    light = UsdLux.SphereLight.Define(stage, Sdf.Path("/SoulLantern/Glow/GlowLight"))
    light.CreateRadiusAttr(GLOW_RADIUS)
    light.AddTranslateOp().Set(Gf.Vec3f(0, CAGE_CENTER_Y + GLOW_HEIGHT_OFFSET, 0))
    light.CreateIntensityAttr(GLOW_INTENSITY)
    light.CreateEnableColorTemperatureAttr(False)
    
    # Disable shadow casting so light escapes the cage
    shadow_api = UsdLux.ShadowAPI.Apply(light.GetPrim())
    shadow_api.CreateShadowEnableAttr(False)
    
    # Create the variant set on the PARENT group
    vset = glow_group_prim.GetVariantSets().AddVariantSet("GlowColor")
    
    for color_name, color_value in [
        ("green",  Gf.Vec3f(0.2, 0.9, 0.4)),
        ("purple", Gf.Vec3f(0.6, 0.2, 0.9)),
        ("blue",   Gf.Vec3f(0.2, 0.5, 1.0)),
        ("red",    Gf.Vec3f(0.9, 0.1, 0.1)),
    ]:
        vset.AddVariant(color_name)
        vset.SetVariantSelection(color_name)
        
        with vset.GetVariantEditContext():
            # Bind orb material — inside the variant
            mat_path = Sdf.Path(f"/SoulLantern/Materials/Glow_{color_name}")
            mat = UsdShade.Material.Get(stage, mat_path)
            UsdShade.MaterialBindingAPI(glow.GetPrim()).Bind(mat)
            
            # Set light color — inside the variant
            light.CreateColorAttr().Set(color_value)
    
    vset.SetVariantSelection("green")
    
def build_materials(stage):
    """Define all lantern materials inside the asset's own scope."""
    
    # --- Metal ---
    metal = UsdShade.Material.Define(stage, Sdf.Path("/SoulLantern/Materials/Metal"))
    metal_shader = UsdShade.Shader.Define(stage, Sdf.Path("/SoulLantern/Materials/Metal/Shader"))
    metal_shader.CreateIdAttr("UsdPreviewSurface")
    metal_shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(0.08, 0.07, 0.06))
    metal_shader.CreateInput("metallic",  Sdf.ValueTypeNames.Float).Set(0.9)
    metal_shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.7)
    metal.CreateSurfaceOutput().ConnectToSource(metal_shader.ConnectableAPI(), "surface")
    
    # --- Glass ---
    glass = UsdShade.Material.Define(stage, Sdf.Path("/SoulLantern/Materials/Glass"))
    glass_shader = UsdShade.Shader.Define(stage, Sdf.Path("/SoulLantern/Materials/Glass/Shader"))
    glass_shader.CreateIdAttr("UsdPreviewSurface")
    glass_shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(0.6, 0.8, 0.75))
    glass_shader.CreateInput("metallic",  Sdf.ValueTypeNames.Float).Set(0.0)
    glass_shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.05)
    glass_shader.CreateInput("opacity",   Sdf.ValueTypeNames.Float).Set(0.25)
    glass_shader.CreateInput("ior",       Sdf.ValueTypeNames.Float).Set(1.5)
    glass.CreateSurfaceOutput().ConnectToSource(glass_shader.ConnectableAPI(), "surface")
    
    # --- Glow variants (one material per color) ---
    glow_colors = {
        "green":  Gf.Vec3f(0.2, 0.9, 0.4),
        "purple": Gf.Vec3f(0.6, 0.2, 0.9),
        "blue":   Gf.Vec3f(0.2, 0.5, 1.0),
        "red":    Gf.Vec3f(0.9, 0.1, 0.1),
    }
    for name, color in glow_colors.items():
        glow = UsdShade.Material.Define(stage, Sdf.Path(f"/SoulLantern/Materials/Glow_{name}"))
        glow_shader = UsdShade.Shader.Define(stage, Sdf.Path(f"/SoulLantern/Materials/Glow_{name}/Shader"))
        glow_shader.CreateIdAttr("UsdPreviewSurface")
        glow_shader.CreateInput("diffuseColor",  Sdf.ValueTypeNames.Color3f).Set(color)
        glow_shader.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(color)
        glow_shader.CreateInput("roughness",     Sdf.ValueTypeNames.Float).Set(1.0)
        glow.CreateSurfaceOutput().ConnectToSource(glow_shader.ConnectableAPI(), "surface")


def bind_materials(stage):
    metal_mat = UsdShade.Material.Get(stage, Sdf.Path("/SoulLantern/Materials/Metal"))
    glass_mat = UsdShade.Material.Get(stage, Sdf.Path("/SoulLantern/Materials/Glass"))  
    UsdShade.MaterialBindingAPI(stage.GetPrimAtPath("/SoulLantern/Base")).Bind(metal_mat)
    UsdShade.MaterialBindingAPI(stage.GetPrimAtPath("/SoulLantern/Cap")).Bind(metal_mat)
    for i in range(CAGE_SIDES):
        UsdShade.MaterialBindingAPI(stage.GetPrimAtPath(f"/SoulLantern/Bars/TopBar_{i}")).Bind(metal_mat)
        UsdShade.MaterialBindingAPI(stage.GetPrimAtPath(f"/SoulLantern/Bars/BottomBar_{i}")).Bind(metal_mat)
        UsdShade.MaterialBindingAPI(stage.GetPrimAtPath(f"/SoulLantern/Bars/LeftBar_{i}")).Bind(metal_mat)
        UsdShade.MaterialBindingAPI(stage.GetPrimAtPath(f"/SoulLantern/Bars/RightBar_{i}")).Bind(metal_mat)
    for i in range(CAGE_SIDES):
        UsdShade.MaterialBindingAPI(stage.GetPrimAtPath(f"/SoulLantern/Panels/Panel_{i}")).Bind(glass_mat)


stage = create_stage()
build_materials(stage)
build_base(stage)
build_cap(stage)
build_panels(stage)
build_glow(stage)
build_bars(stage)
bind_materials(stage)
stage.Save()