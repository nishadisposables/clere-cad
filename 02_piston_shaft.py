import sys, os
sys.path.insert(0, r"C:\CLERE Cad")
os.chdir(r"C:\CLERE Cad")

import FreeCAD as App
import Part
import os
from params import PARAMS

# Extract parameters (with safe .get() defaults)
bore_diameter              = PARAMS.get("bore_diameter", 56.0)
piston_clearance_diametral = PARAMS.get("piston_clearance_diametral", 0.15)
piston_length              = PARAMS.get("piston_length", 48.0)
stroke_length              = PARAMS.get("stroke_length", 60.0)
shaft_diameter             = PARAMS.get("shaft_diameter", 20.0)
liner_length               = PARAMS.get("liner_length", 160.0)
cylinder_A_inner_z         = PARAMS.get("cylinder_A_inner_z", -142.5)
cylinder_B_inner_z         = PARAMS.get("cylinder_B_inner_z", 142.5)
stroke_offset              = PARAMS.get("stroke_offset", 0.0)

# Central translator core
translator_length          = PARAMS.get("translator_length", 64.0)
translator_core_width      = PARAMS.get("translator_core_width", 28.0)

# Ceramic thermal barrier
ceramic_barrier_length     = PARAMS.get("ceramic_barrier_length", 18.0)
ceramic_barrier_od         = PARAMS.get("ceramic_barrier_od", 28.0)

# Magnet stack parameters
magnet_layers              = PARAMS.get("magnet_layers", 3)
magnet_layer_thickness     = PARAMS.get("magnet_layer_thickness", 2.5)
magnet_air_gap             = PARAMS.get("magnet_air_gap", 1.2)
magnet_pole_segments       = PARAMS.get("magnet_pole_segments", 4)
magnet_pole_gap            = PARAMS.get("magnet_pole_gap", 1.5)

# Positioning defaults
translator_center_z        = PARAMS.get("translator_center_z", 0.0)

# Derived dimensions
piston_od       = bore_diameter - piston_clearance_diametral      # 55.85 mm
piston_radius   = piston_od / 2.0                                 # 27.925 mm
shaft_radius    = shaft_diameter / 2.0                            # 10.0 mm

core_half_width = translator_core_width / 2.0                   # 14.0 mm
translator_half_z = translator_length / 2.0                     # 32.0 mm

ceramic_barrier_radius = ceramic_barrier_od / 2.0               # 14.0 mm

magnet_segment_z_length = (
    translator_length - (magnet_pole_segments - 1) * magnet_pole_gap
) / magnet_pole_segments                                            # 14.875 mm

# Z-axis layout — coupled alternating-stroke engine, centred on Z = 0
# Coupling_Shaft spans [-205.0, +205.0] (length 410.0 mm)
# Cylinder_A (-Z side): inner at -142.5, outer at -302.5, midpoint at -222.5
# Cylinder_B (+Z side): inner at +142.5, outer at +302.5, midpoint at +222.5
z_A_outer = cylinder_A_inner_z - liner_length   # -302.5
z_B_outer = cylinder_B_inner_z + liner_length   # +302.5
# Crown positions derived from cylinder midpoints minus half piston length
half_piston = piston_length / 2.0
z_A_mid   = (z_A_outer + cylinder_A_inner_z) / 2.0 - half_piston   # -246.5
z_B_mid   = (cylinder_B_inner_z + z_B_outer) / 2.0 + half_piston   # +246.5

# Piston crowns at neutral stroke_offset = 0 (inward-shifted so crowns touch outer ends and bases touch inner faces)
piston_crown_z_a = z_A_mid    # -246.5
piston_crown_z_b = z_B_mid    # +246.5

# Piston bodies extend inward from crowns toward centre (stator side)
piston_a_base_z = piston_crown_z_a               # -246.5 (crown at -246.5, body inward to -198.5)
piston_b_base_z = piston_crown_z_b - piston_length   # +198.5 (crown at +246.5, body inward to +198.5)

# Coupling shaft spans [-205.0, +205.0] = 410 mm, overlapping piston bodies
# by ~6.5 mm on each side so the assembly stays connected at full stroke.
shaft_length   = PARAMS["shaft_length"]
shaft_base_z   = -shaft_length / 2.0   # -205.0

# Translator core centered at Z = 0
translator_core_base_z = translator_center_z - translator_half_z   # -32.0

ceramic_barrier_A_base_z = translator_core_base_z - ceramic_barrier_length   # -50.0
ceramic_barrier_B_base_z = translator_core_base_z + translator_length        # +32.0

# Create a dedicated "PistonShaft" document (always fresh, never pollute FinnedCylinder)
if "PistonShaft" in App.listDocuments():
    App.closeDocument("PistonShaft")
doc = App.newDocument("PistonShaft")
App.setActiveDocument("PistonShaft")

def add_part(name, shape, target_doc=doc):
    """Create a Feature object, validate shape, print name/volume/BBox."""
    assert shape.isValid() and not shape.isNull(), f"{name} shape invalid or null"
    obj = target_doc.addObject("Part::Feature", name)
    obj.Shape = shape
    bb = shape.BoundBox
    print(f"{name}: Volume={shape.Volume:.3f} mm^3, "
          f"BBox=({bb.XMin:.2f}, {bb.YMin:.2f}, {bb.ZMin:.2f}) to "
          f"({bb.XMax:.2f}, {bb.YMax:.2f}, {bb.ZMax:.2f})")
    return obj

# ---- Coupling Shaft (Ø20 × 410 mm, spans -205 … +205) ----------------
shaft_shape = Part.makeCylinder(
    shaft_radius,
    shaft_length,
    App.Vector(0, 0, shaft_base_z),
)
# ---- Piston A (Ø55.85 × 48 mm, crown -246.5, body -246.5 … -198.5) ----
piston_a_shape = Part.makeCylinder(
    piston_radius,
    piston_length,
    App.Vector(0, 0, piston_a_base_z),
)
piston_a_obj = add_part("Piston_A", piston_a_shape)

# ---- Piston B (Ø55.85 × 48 mm, crown +246.5, body +198.5 … +246.5) ----
piston_b_shape = Part.makeCylinder(
    piston_radius,
    piston_length,
    App.Vector(0, 0, piston_b_base_z),
)
piston_b_obj = add_part("Piston_B", piston_b_shape)
shaft_obj = add_part("Coupling_Shaft", shaft_shape)

# ---- Translator Core (28 × 28 × 64 mm box, centred at Z = 0) -------
translator_core_shape = Part.makeBox(
    translator_core_width,
    translator_core_width,
    translator_length,
    App.Vector(-core_half_width, -core_half_width, translator_core_base_z),
)
translator_core_obj = add_part("Translator_Core", translator_core_shape)

# ---- Ceramic Barrier A (Ø28 × 18 mm cylinder, -56 … -38 mm) -------
ceramic_barrier_A_shape = Part.makeCylinder(
    ceramic_barrier_radius,
    ceramic_barrier_length,
    App.Vector(0, 0, ceramic_barrier_A_base_z),
)
ceramic_barrier_A_obj = add_part("Ceramic_Barrier_A", ceramic_barrier_A_shape)

# ---- Ceramic Barrier B (Ø28 × 18 mm cylinder, +38 … +56 mm) -------
ceramic_barrier_B_shape = Part.makeCylinder(
    ceramic_barrier_radius,
    ceramic_barrier_length,
    App.Vector(0, 0, ceramic_barrier_B_base_z),
)
ceramic_barrier_B_obj = add_part("Ceramic_Barrier_B", ceramic_barrier_B_shape)
def build_magnet_stack(face_normal):
    """Return a list of box solids for one face (+X, -X, +Y, -Y)."""
    boxes = []
    for layer in range(magnet_layers):
        rad_start = core_half_width + layer * (magnet_layer_thickness + magnet_air_gap)
        rad_end   = rad_start + magnet_layer_thickness
        for seg in range(magnet_pole_segments):
            z_start = -translator_half_z + seg * (magnet_segment_z_length + magnet_pole_gap)
            z_end   = z_start + magnet_segment_z_length
            if face_normal == "+X":
                box = Part.makeBox(
                    magnet_layer_thickness,
                    translator_core_width,
                    magnet_segment_z_length,
                    App.Vector(rad_start, -core_half_width, z_start),
                )
            elif face_normal == "-X":
                box = Part.makeBox(
                    magnet_layer_thickness,
                    translator_core_width,
                    magnet_segment_z_length,
                    App.Vector(-rad_end, -core_half_width, z_start),
                )
            elif face_normal == "+Y":
                box = Part.makeBox(
                    translator_core_width,
                    magnet_layer_thickness,
                    magnet_segment_z_length,
                    App.Vector(-core_half_width, rad_start, z_start),
                )
            elif face_normal == "-Y":
                box = Part.makeBox(
                    translator_core_width,
                    magnet_layer_thickness,
                    magnet_segment_z_length,
                    App.Vector(-core_half_width, -rad_end, z_start),
                )
            else:
                raise ValueError(f"Unknown face normal: {face_normal}")
            boxes.append(box)
    return boxes


magnet_faces = {
    "Magnet_Stack_PosX": "+X",
    "Magnet_Stack_NegX": "-X",
    "Magnet_Stack_PosY": "+Y",
    "Magnet_Stack_NegY": "-Y",
}

magnet_objs = {}
for part_name, face in magnet_faces.items():
    stack_boxes = build_magnet_stack(face)
    stack_compound = Part.makeCompound(stack_boxes)
    magnet_objs[part_name] = add_part(part_name, stack_compound)

# ----------------------------------------------------------------------
# 6. Recompute document
# ----------------------------------------------------------------------
doc.recompute()

# ----------------------------------------------------------------------
# 7. Fit view if GUI is up
# ----------------------------------------------------------------------
if App.GuiUp:
    import FreeCADGui as Gui
    Gui.SendMsgToActiveView("ViewFit")

# ----------------------------------------------------------------------
# 8. Export all solids together to STEP
# ----------------------------------------------------------------------
import os as _os
_os.makedirs("exports", exist_ok=True)
step_path = "exports/02_piston_shaft.step"

all_objects = [
    piston_a_obj,
    piston_b_obj,
    shaft_obj,
    translator_core_obj,
    ceramic_barrier_A_obj,
    ceramic_barrier_B_obj,
    magnet_objs["Magnet_Stack_PosX"],
    magnet_objs["Magnet_Stack_NegX"],
    magnet_objs["Magnet_Stack_PosY"],
    magnet_objs["Magnet_Stack_NegY"],
]

Part.export(all_objects, step_path)
print(f"Exported STEP to {step_path}")