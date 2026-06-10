from pxr import Usd, UsdGeom, UsdShade, UsdLux, Gf, Sdf
import os, math, sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
MATERIALS_PATH = os.path.join(PROJECT_ROOT, "materials/materials.usda")
                                            
# =============================================================================
# PROJECT SETTINGS
# =============================================================================

PROJECT_ROOT_PATH = os.path.join(PROJECT_ROOT, "assembly/project_root.usda")

# =============================================================================
# OUTPUT
# =============================================================================

OUTPUT_PATH       = os.path.join(PROJECT_ROOT, "assets/props/cauldron.usda")

# =============================================================================
# CAULDRON PARAMETERS
# All values in centimeters.
# =============================================================================

# --- Body ---
BODY_RINGS       = 8      # number of horizontal rings defining the bowl profile
BODY_MAX_RADIUS  = 12.0   # widest point at the top
BODY_MIN_RADIUS  = 5.0    # narrowest point at the bottom
BODY_HEIGHT      = 14.0   # total height of the bowl
BODY_SIDES       = 12     # smoothness of the bowl (more sides = rounder)

# --- Rim ---
RIM_HEIGHT       = 1.5    # height of the rim ring
RIM_RADIUS       = 13.0
RIM_INNER_RADIUS = BODY_MAX_RADIUS   # slightly wider than BODY_MAX_RADIUS

# --- Legs ---
LEG_HEIGHT       = 8.0    # how tall each leg is
LEG_RADIUS       = 1.2    # thickness of each leg
LEG_SPLAY        = 12.0    # how far outward legs angle from center
LEG_SIDES = 8

# --- Contents ---
CONTENTS_RADIUS  = 10.5   # slightly smaller than BODY_MAX_RADIUS
CONTENTS_Y       = 18.0   # height of liquid surface inside bowl

# =============================================================================
# DERIVED VALUES
# =============================================================================

TOTAL_HEIGHT = LEG_HEIGHT + BODY_HEIGHT + RIM_HEIGHT

def create_stage():
    stage = Usd.Stage.CreateNew(OUTPUT_PATH)
    
    stage.GetRootLayer().subLayerPaths.append(PROJECT_ROOT_PATH)
    # stage.GetRootLayer().subLayerPaths.append(MATERIALS_PATH) 
    
    root = UsdGeom.Xform.Define(stage, Sdf.Path("/Cauldron"))
    stage.SetDefaultPrim(root.GetPrim())
    
    stage.Save()
    return stage

def build_body(stage):
    
    # Step 1 - calculate vertices
    all_verts = []
    for i in range(BODY_RINGS):
        t = i / (BODY_RINGS - 1)
        radius = BODY_MIN_RADIUS + (BODY_MAX_RADIUS - BODY_MIN_RADIUS) * math.sin(t * math.pi / 2)
        y = LEG_HEIGHT + (t * BODY_HEIGHT)
        for j in range(BODY_SIDES):
            angle = (2 * math.pi / BODY_SIDES) * j
            x = radius * math.cos(angle)
            z = radius * math.sin(angle)
            all_verts.append((x, y, z))

    # Step 2 - define faces
    face_vertex_counts = []
    face_vertex_indices = []
    for i in range(BODY_RINGS - 1):
        for j in range(BODY_SIDES):
            next_j = (j + 1) % BODY_SIDES
            bottom_left  = i * BODY_SIDES + j
            bottom_right = i * BODY_SIDES + next_j
            top_left     = (i + 1) * BODY_SIDES + j
            top_right    = (i + 1) * BODY_SIDES + next_j
            face_vertex_counts.append(4)
            face_vertex_indices.extend([bottom_left, bottom_right, top_right, top_left])

    # Step 3 - close the bottom
    center_y = LEG_HEIGHT
    center_idx = len(all_verts)
    all_verts.append((0, center_y, 0))
    for j in range(BODY_SIDES):
        next_j = (j + 1) % BODY_SIDES
        face_vertex_counts.append(3)
        face_vertex_indices.extend([j, next_j, center_idx])

    # Step 4 - create the mesh
    body_mesh = UsdGeom.Mesh.Define(stage, Sdf.Path("/Cauldron/Body"))
    body_mesh.CreatePointsAttr([Gf.Vec3f(x, y, z) for (x, y, z) in all_verts])
    body_mesh.CreateFaceVertexCountsAttr(face_vertex_counts)
    body_mesh.CreateFaceVertexIndicesAttr(face_vertex_indices)
    body_mesh.CreateSubdivisionSchemeAttr("none")
    
def build_rim(stage):
    
    y_bottom = LEG_HEIGHT + BODY_HEIGHT
    y_top    = LEG_HEIGHT + BODY_HEIGHT + RIM_HEIGHT
    
    # Calculate the four rings of vertices
    outer_bottom = []
    inner_bottom = []
    outer_top    = []
    inner_top    = []
    
    for j in range(BODY_SIDES):
        angle = (2 * math.pi / BODY_SIDES) * j
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        
        outer_bottom.append((RIM_RADIUS       * cos_a, y_bottom, RIM_RADIUS       * sin_a))
        inner_bottom.append((RIM_INNER_RADIUS * cos_a, y_bottom, RIM_INNER_RADIUS * sin_a))
        outer_top.append(   (RIM_RADIUS       * cos_a, y_top,    RIM_RADIUS       * sin_a))
        inner_top.append(   (RIM_INNER_RADIUS * cos_a, y_top,    RIM_INNER_RADIUS * sin_a))
    
    # Combine all vertices into one flat list
    # Indices: outer_bottom=0, inner_bottom=1, outer_top=2, inner_top=3
    # Each ring has BODY_SIDES vertices
    all_verts = outer_bottom + inner_bottom + outer_top + inner_top
    
    n = BODY_SIDES  # shorthand
    
    face_vertex_counts  = []
    face_vertex_indices = []
    
    for j in range(n):
        next_j = (j + 1) % n
        
        # Index helpers for each ring
        ob_curr = j           # outer bottom
        ob_next = next_j
        ib_curr = n + j       # inner bottom
        ib_next = n + next_j
        ot_curr = 2*n + j     # outer top
        ot_next = 2*n + next_j
        it_curr = 3*n + j     # inner top
        it_next = 3*n + next_j
        
        # Top face — flat ring visible from above
        face_vertex_counts.append(4)
        face_vertex_indices.extend([ot_curr, ot_next, it_next, it_curr])
        
        # Bottom face
        face_vertex_counts.append(4)
        face_vertex_indices.extend([ob_curr, ib_curr, ib_next, ob_next])
        
        # Outer wall
        face_vertex_counts.append(4)
        face_vertex_indices.extend([ob_curr, ob_next, ot_next, ot_curr])
        
        # Inner wall
        face_vertex_counts.append(4)
        face_vertex_indices.extend([ib_curr, it_curr, it_next, ib_next])
    
    # Create the mesh
    rim_mesh = UsdGeom.Mesh.Define(stage, Sdf.Path("/Cauldron/Rim"))
    rim_mesh.CreatePointsAttr([Gf.Vec3f(x, y, z) for (x, y, z) in all_verts])
    rim_mesh.CreateFaceVertexCountsAttr(face_vertex_counts)
    rim_mesh.CreateFaceVertexIndicesAttr(face_vertex_indices)
    rim_mesh.CreateSubdivisionSchemeAttr("none")
    
def build_content(stage):
    liquid = UsdGeom.Cylinder.Define(stage, Sdf.Path("/Cauldron/Content"))
    liquid.CreateRadiusAttr(CONTENTS_RADIUS)
    liquid.CreateHeightAttr(0.2)
    liquid.CreateAxisAttr("Y")
    liquid.AddTranslateOp().Set(Gf.Vec3f(0, CONTENTS_Y, 0))
    
def build_legs(stage):
    
    for i in range(3):
        angle = (2 * math.pi / 3) * i
        
        # Define the two endpoints of the leg
        # Top — where the leg meets the cauldron bottom (high, near center)
        top = Gf.Vec3d(
            (LEG_SPLAY * 0.2) * math.cos(angle),
            LEG_HEIGHT + 1.5,    # push slightly into the body to close the gap
            (LEG_SPLAY * 0.2) * math.sin(angle)
        )
        # Bottom — the foot on the ground (splayed outward)
        bottom = Gf.Vec3d(
            LEG_SPLAY * math.cos(angle),
            0.0,
            LEG_SPLAY * math.sin(angle)
        )
        
        # Direction from top to bottom, and the leg's true length
        direction = bottom - top
        length = direction.GetLength()
        direction = direction.GetNormalized()
        
        # Midpoint — where the cylinder center sits
        midpoint = (top + bottom) * 0.5
        
        # Rotation that aligns cylinder up-axis (0,1,0) to leg direction
        rotation = Gf.Rotation(Gf.Vec3d(0, 1, 0), direction)
        
        # Build transform matrix
        matrix = Gf.Matrix4d(1.0)
        matrix.SetRotate(rotation)
        matrix.SetTranslateOnly(midpoint)
        
        # Xform to hold the transform
        leg_xform_path = Sdf.Path(f"/Cauldron/Legs/Leg_{i}")
        leg_xform = UsdGeom.Xform.Define(stage, leg_xform_path)
        leg_xform.AddTransformOp().Set(matrix)
        
        # Cylinder as child — pure geometry
        leg_path = Sdf.Path(f"/Cauldron/Legs/Leg_{i}/Cylinder")
        leg = UsdGeom.Cylinder.Define(stage, leg_path)
        leg.CreateRadiusAttr(1.6)    # slightly thicker than before
        leg.CreateHeightAttr(length)
        leg.CreateAxisAttr("Y")
        
def build_materials(stage):
    """Define cauldron materials inside the asset's own scope."""
    
    # --- Metal (cast iron) ---
    metal = UsdShade.Material.Define(stage, Sdf.Path("/Cauldron/Materials/Metal"))
    metal_shader = UsdShade.Shader.Define(stage, Sdf.Path("/Cauldron/Materials/Metal/Shader"))
    metal_shader.CreateIdAttr("UsdPreviewSurface")
    metal_shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(0.13, 0.13, 0.14))
    metal_shader.CreateInput("metallic",  Sdf.ValueTypeNames.Float).Set(0.05)
    metal_shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.06)
    metal.CreateSurfaceOutput().ConnectToSource(metal_shader.ConnectableAPI(), "surface")
    
    # --- Liquid (bubbling green) ---
    liquid = UsdShade.Material.Define(stage, Sdf.Path("/Cauldron/Materials/Liquid"))
    liquid_shader = UsdShade.Shader.Define(stage, Sdf.Path("/Cauldron/Materials/Liquid/Shader"))
    liquid_shader.CreateIdAttr("UsdPreviewSurface")
    liquid_shader.CreateInput("diffuseColor",  Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(0.05, 0.35, 0.05))
    liquid_shader.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(0.0, 0.25, 0.0))
    liquid_shader.CreateInput("metallic",  Sdf.ValueTypeNames.Float).Set(0.0)
    liquid_shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.8)
    liquid.CreateSurfaceOutput().ConnectToSource(liquid_shader.ConnectableAPI(), "surface")
        
def bind_materials(stage):
    metal_mat  = UsdShade.Material.Get(stage, Sdf.Path("/Cauldron/Materials/Metal"))
    liquid_mat = UsdShade.Material.Get(stage, Sdf.Path("/Cauldron/Materials/Liquid"))
    
    UsdShade.MaterialBindingAPI(stage.GetPrimAtPath("/Cauldron/Body")).Bind(metal_mat)
    UsdShade.MaterialBindingAPI(stage.GetPrimAtPath("/Cauldron/Rim")).Bind(metal_mat)
    
    for i in range(3):
        UsdShade.MaterialBindingAPI(stage.GetPrimAtPath(f"/Cauldron/Legs/Leg_{i}/Cylinder")).Bind(metal_mat)
    
    UsdShade.MaterialBindingAPI(stage.GetPrimAtPath("/Cauldron/Content")).Bind(liquid_mat)
    
stage = create_stage()
build_materials(stage)
build_body(stage)
build_rim(stage)
build_legs(stage)
build_content(stage)
bind_materials(stage)
stage.Save()