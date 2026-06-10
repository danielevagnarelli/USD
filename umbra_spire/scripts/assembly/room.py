from pxr import Usd, UsdGeom, UsdShade, UsdLux, Gf, Sdf
import os, math, sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
MATERIALS_PATH = os.path.join(PROJECT_ROOT, "materials/materials.usda")
                                            
# =============================================================================
# PROJECT SETTINGS
# =============================================================================

PROJECT_ROOT_PATH = os.path.join(PROJECT_ROOT, "assembly/project_root.usda")

# =============================================================================
# ASSETS PATHS
# =============================================================================

LANTERN_PATH  = os.path.join(PROJECT_ROOT, "assets/props/soul_lantern.usda")
CAULDRON_PATH = os.path.join(PROJECT_ROOT, "assets/props/cauldron.usda")

# =============================================================================
# OUTPUT
# =============================================================================

OUTPUT_PATH = os.path.join(PROJECT_ROOT, "assembly/room.usda")

# =============================================================================
# ROOM PARAMETERS
# All values in centimeters.
# =============================================================================

ROOM_WIDTH  = 150.0    # X axis
ROOM_DEPTH  = 150.0    # Z axis
ROOM_HEIGHT = 200.0    # Y axis

# --- Shelf ---
SHELF_HEIGHT = 80.0    # how high the shelf sits on the wall
SHELF_DEPTH  = 20.0    # how deep the shelf protrudes from the wall
SHELF_WIDTH  = 40.0    # how wide the shelf is

# --- Asset placement ---
LANTERN_CORNER_OFFSET = 0.5    # how far from center, as fraction of half-room
LANTERN_SHELF_OFFSET  = 0.9    # how close to wall the shelf lantern sits

# --- Asset scale ---
ASSET_SCALE = 2.0              # scale all assets uniformly


def create_stage():
    stage = Usd.Stage.CreateNew(OUTPUT_PATH)
    
    stage.GetRootLayer().subLayerPaths.append(PROJECT_ROOT_PATH)
    stage.GetRootLayer().subLayerPaths.append(MATERIALS_PATH)
    
    root = UsdGeom.Xform.Define(stage, Sdf.Path("/Room"))
    stage.SetDefaultPrim(root.GetPrim())
    
    stage.Save()
    return stage


def build_floor(stage):
    floor_mesh = UsdGeom.Mesh.Define(stage, Sdf.Path("/Room/Floor"))
    
    hw = ROOM_WIDTH / 2.0
    hd = ROOM_DEPTH / 2.0
    
    floor_mesh.CreatePointsAttr([
        Gf.Vec3f(-hw, 0, -hd),
        Gf.Vec3f( hw, 0, -hd),
        Gf.Vec3f( hw, 0,  hd),
        Gf.Vec3f(-hw, 0,  hd),
    ])
    floor_mesh.CreateFaceVertexCountsAttr([4])
    floor_mesh.CreateFaceVertexIndicesAttr([0, 1, 2, 3])
    floor_mesh.CreateSubdivisionSchemeAttr("none")


def build_walls(stage):
    
    hw = ROOM_WIDTH  / 2.0
    hd = ROOM_DEPTH  / 2.0
    h  = ROOM_HEIGHT
    
    walls = {
        "Front" : [(-hw, 0, hd),  ( hw, 0, hd),  ( hw, h, hd),  (-hw, h, hd)],
        "Back"  : [( hw, 0,-hd),  (-hw, 0,-hd),  (-hw, h,-hd),  ( hw, h,-hd)],
        "Left"  : [(-hw, 0,-hd),  (-hw, 0, hd),  (-hw, h, hd),  (-hw, h,-hd)],
        "Right" : [( hw, 0, hd),  ( hw, 0,-hd),  ( hw, h,-hd),  ( hw, h, hd)],
    }
    
    for wall_name, verts in walls.items():
        wall_mesh = UsdGeom.Mesh.Define(stage, Sdf.Path(f"/Room/Walls/{wall_name}"))
        wall_mesh.CreatePointsAttr([Gf.Vec3f(x, y, z) for (x, y, z) in verts])
        wall_mesh.CreateFaceVertexCountsAttr([4])
        wall_mesh.CreateFaceVertexIndicesAttr([0, 1, 2, 3])
        wall_mesh.CreateSubdivisionSchemeAttr("none")


def build_shelf(stage):
    # Small shelf on the right wall
    hw = ROOM_WIDTH / 2.0
    
    shelf_mesh = UsdGeom.Mesh.Define(stage, Sdf.Path("/Room/Shelf"))
    
    # Shelf is a flat box protruding from the right wall
    x1 = hw                      # flush with right wall
    x2 = hw - SHELF_DEPTH        # protrudes inward
    z1 = -SHELF_WIDTH / 2.0
    z2 =  SHELF_WIDTH / 2.0
    y1 = SHELF_HEIGHT
    y2 = SHELF_HEIGHT + 2.0      # 2cm thick shelf
    
    verts = [
        # Bottom face
        (x1, y1, z1), (x2, y1, z1), (x2, y1, z2), (x1, y1, z2),
        # Top face
        (x1, y2, z1), (x2, y2, z1), (x2, y2, z2), (x1, y2, z2),
    ]
    
    shelf_mesh.CreatePointsAttr([Gf.Vec3f(x, y, z) for (x, y, z) in verts])
    shelf_mesh.CreateFaceVertexCountsAttr([4, 4, 4, 4, 4, 4])
    shelf_mesh.CreateFaceVertexIndicesAttr([
        0, 1, 2, 3,    # bottom
        4, 5, 6, 7,    # top
        0, 4, 5, 1,    # front
        3, 2, 6, 7,    # back
        0, 3, 7, 4,    # left
        1, 2, 6, 5,    # right
    ])
    shelf_mesh.CreateSubdivisionSchemeAttr("none")


def build_lighting(stage):
    # Dim ambient dome light — just enough to see the room
    # The lanterns provide the real dramatic lighting
    dome = UsdLux.DomeLight.Define(stage, Sdf.Path("/Room/DomeLight"))
    dome.CreateIntensityAttr(200.0)


def place_assets(stage):
    
    hw = ROOM_WIDTH  / 2.0
    hd = ROOM_DEPTH  / 2.0
    
    # --- Place cauldron at center ---
    cauldron_xform = UsdGeom.Xform.Define(stage, Sdf.Path("/Room/Cauldron"))
    cauldron_xform.AddScaleOp().Set(Gf.Vec3f(ASSET_SCALE, ASSET_SCALE, ASSET_SCALE))
    cauldron_prim = cauldron_xform.GetPrim()
    cauldron_prim.GetReferences().AddReference(CAULDRON_PATH)
    
    # --- Define lantern positions and colors ---
    lanterns = [
        ("Lantern_Green",  (-hw * LANTERN_CORNER_OFFSET, 0, -hd * LANTERN_CORNER_OFFSET), "green"),
        ("Lantern_Purple", ( hw * LANTERN_CORNER_OFFSET, 0, -hd * LANTERN_CORNER_OFFSET), "purple"),
        ("Lantern_Blue",   (-hw * LANTERN_CORNER_OFFSET, 0,  hd * LANTERN_CORNER_OFFSET), "blue"),
        ("Lantern_Red", ( hw - SHELF_DEPTH, SHELF_HEIGHT + 2.0, 0.0), "red"),
    ]
    
    for name, position, color in lanterns:
        
        # Create Xform for position and scale
        lantern_xform = UsdGeom.Xform.Define(stage, Sdf.Path(f"/Room/{name}"))
        lantern_xform.AddTranslateOp().Set(Gf.Vec3f(*position))
        lantern_xform.AddScaleOp().Set(Gf.Vec3f(ASSET_SCALE, ASSET_SCALE, ASSET_SCALE))
        
        # Reference the lantern asset
        lantern_prim = lantern_xform.GetPrim()
        lantern_prim.GetReferences().AddReference(LANTERN_PATH)
        
        # When a prim is referenced, the referenced asset's root prim
        # (SoulLantern) merges into the referencing Xform. So the GlowOrb
        # is now directly under /Room/{name}/GlowOrb (not .../SoulLantern/GlowOrb)
        orb_path = Sdf.Path(f"/Room/{name}/Glow")   # changed from /GlowOrb
        orb_prim = stage.GetPrimAtPath(orb_path)
        if orb_prim.IsValid():
            orb_prim.GetVariantSets().GetVariantSet("GlowColor").SetVariantSelection(color)
        else:
            print(f"WARNING: could not find GlowOrb for {name} at {orb_path}")
            
def build_materials(stage):
    """Define room surface materials inside the room's own scope."""
    
    # --- Stone (floor and walls) ---
    stone = UsdShade.Material.Define(stage, Sdf.Path("/Room/Materials/Stone"))
    stone_shader = UsdShade.Shader.Define(stage, Sdf.Path("/Room/Materials/Stone/Shader"))
    stone_shader.CreateIdAttr("UsdPreviewSurface")
    stone_shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(0.25, 0.24, 0.22))  # dark grey stone
    stone_shader.CreateInput("metallic",  Sdf.ValueTypeNames.Float).Set(0.0)
    stone_shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.9)   # very rough stone
    stone.CreateSurfaceOutput().ConnectToSource(stone_shader.ConnectableAPI(), "surface")
    
def bind_room_materials(stage):
    stone_mat = UsdShade.Material.Get(stage, Sdf.Path("/Room/Materials/Stone"))
    
    UsdShade.MaterialBindingAPI(stage.GetPrimAtPath("/Room/Floor")).Bind(stone_mat)
    UsdShade.MaterialBindingAPI(stage.GetPrimAtPath("/Room/Shelf")).Bind(stone_mat)
    
    for wall in ["Front", "Back", "Left", "Right"]:
        UsdShade.MaterialBindingAPI(stage.GetPrimAtPath(f"/Room/Walls/{wall}")).Bind(stone_mat)


stage = create_stage()
build_materials(stage)
build_floor(stage)
build_walls(stage)
build_shelf(stage)
build_lighting(stage)
place_assets(stage)
bind_room_materials(stage)
stage.Save()
