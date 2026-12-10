# 05_casing_exhaust.py — Closed 4-rod frame with cylinder-side exhaust ports
import sys, os, math
sys.path.insert(0, r"C:\CLERE Cad")
os.chdir(r"C:\CLERE Cad")

import FreeCAD as App
import Part
from params import PARAMS

liner_length = PARAMS.get("liner_length", 160.0)
fin_tip_diameter = PARAMS.get("fin_tip_diameter", 116.0)
fin_tip_radius = fin_tip_diameter / 2.0
liner_outer_radius = PARAMS.get("bore_diameter", 56.0) / 2.0 + PARAMS.get("liner_wall", 5.0)

cylinder_A_inner_z = PARAMS.get("cylinder_A_inner_z", -142.5)
cylinder_B_inner_z = PARAMS.get("cylinder_B_inner_z", 142.5)

z_A_outer = cylinder_A_inner_z - liner_length      # -302.5
z_B_outer = cylinder_B_inner_z + liner_length      # +302.5

# Frame & casing parameters
end_plate_thick = PARAMS.get("end_plate_thickness", 10.0)
end_plate_hub_r = PARAMS.get("end_plate_hub_outer_r", 42.0)
end_plate_ear_r = PARAMS.get("end_plate_ear_radius", 11.0)
end_plate_web = PARAMS.get("end_plate_web_thickness", 8.0)

tie_rod_pcd_r = PARAMS.get("tie_rod_pcd_radius", 72.0)
tie_rod_r = PARAMS.get("tie_rod_radius", 6.0)
tie_rod_angles = PARAMS.get("tie_rod_angles_deg", [45.0, 135.0, 225.0, 315.0])

stator_mount_z_span = PARAMS.get("stator_mount_z_span", 40.0)
stator_mount_collar_t = PARAMS.get("stator_mount_collar_thickness", 6.0)

exhaust_port_bore_r = PARAMS.get("exhaust_port_bore_radius", 11.0)
exhaust_port_wall = PARAMS.get("exhaust_port_wall_thickness", 3.5)
exhaust_port_len = PARAMS.get("exhaust_port_length", 26.0)
exhaust_port_angle = PARAMS.get("exhaust_port_angle_deg", 0.0)
exhaust_port_axial_off = PARAMS.get("exhaust_port_axial_offset_from_outer", 18.0)

# Cylinder outer ends (where end plates sit)
ep_A_z0 = z_A_outer - end_plate_thick      # -312.5
ep_A_z1 = z_A_outer                        # -302.5
ep_B_z0 = z_B_outer                        # +302.5
ep_B_z1 = z_B_outer + end_plate_thick      # +312.5

# Tie rods span full frame length
tie_z0 = ep_A_z0                           # -312.5
tie_z1 = ep_B_z1                           # +312.5

# Stator mount collars around Z = 0
stator_z0 = -stator_mount_z_span / 2.0     # -20.0
stator_z1 = stator_mount_z_span / 2.0      # +20.0

# Exhaust ports on cylinder barrels near outer combustion ends (+X direction)
exh_A_z = z_A_outer + exhaust_port_axial_off   # -284.5
# --- BDC (inner-end) exhaust port placement (valveless 2-stroke blowdown) ---
liner_outer_r       = PARAMS.get("bore_diameter", 56.0) / 2.0 + PARAMS.get("liner_wall", 5.0)  # 33.0
half_stroke         = PARAMS.get("stroke_length", 60.0) / 2.0                                   # 30.0
bdc_clearance       = PARAMS.get("exhaust_port_bdc_clearance", 14.0)                            # bore_r + wall_t
use_bdc_mode        = PARAMS.get("exhaust_port_bdc_mode", True)

# Crown neutral positions (match 02_piston_shaft.py / 06_presentation_motion.py)
crown_A_0 = -246.5
crown_B_0 = +246.5
# BDC = crown at inner-most position (piston toe at inner face with safety clearance)
touch_clr = PARAMS.get("touch_clearance_mm", 0.25)
piston_len = PARAMS.get("piston_length", 48.0)
crown_A_BDC = cylinder_A_inner_z - touch_clr - piston_len   # -142.5 - 0.25 - 48 = -190.75
crown_B_BDC = cylinder_B_inner_z + touch_clr + piston_len   # +142.5 + 0.25 + 48 = +190.75

port_A_z_explicit = PARAMS.get("exhaust_port_A_z", None)
port_B_z_explicit = PARAMS.get("exhaust_port_B_z", None)

if use_bdc_mode:
    exh_A_z = port_A_z_explicit if port_A_z_explicit is not None else (crown_A_BDC - bdc_clearance)
    exh_B_z = port_B_z_explicit if port_B_z_explicit is not None else (crown_B_BDC + bdc_clearance)
    print(f"[BDC] Crown_A_BDC={crown_A_BDC:.2f}  Crown_B_BDC={crown_B_BDC:.2f}  -> ExhaustPort_A_z={exh_A_z:.2f}  ExhaustPort_B_z={exh_B_z:.2f}")
else:
    exh_A_z = z_A_outer + exhaust_port_axial_off
    exh_B_z = z_B_outer - exhaust_port_axial_off
    print(f"[TDC-legacy] ExhaustPort_A_z={exh_A_z:.2f}  ExhaustPort_B_z={exh_B_z:.2f}")

if "CasingExhaust" in App.listDocuments():
    App.closeDocument("CasingExhaust")
doc = App.newDocument("CasingExhaust")
App.setActiveDocument("CasingExhaust")

def add_part(name, shape, target_doc=doc):
    assert shape.isValid() and not shape.isNull(), f"{name} invalid"
    obj = target_doc.addObject("Part::Feature", name)
    obj.Shape = shape
    bb = shape.BoundBox
    print(f"{name}: Vol={shape.Volume:.3f} mm^3 BBox ({bb.XMin:.1f},{bb.YMin:.1f},{bb.ZMin:.1f})-({bb.XMax:.1f},{bb.YMax:.1f},{bb.ZMax:.1f})")
    return obj

def make_end_plate(name, z0, z1):
    h = z1 - z0
    outer = Part.makeCylinder(tie_rod_pcd_r + end_plate_ear_r, h, App.Vector(0, 0, z0))
    plate = outer
    for a in tie_rod_angles:
        ar = math.radians(a)
        ear = Part.makeCylinder(end_plate_ear_r, h,
                                App.Vector(tie_rod_pcd_r * math.cos(ar), tie_rod_pcd_r * math.sin(ar), z0))
        plate = plate.fuse(ear)
    return add_part(name, plate)

def make_tie_rod(name, angle_deg, z_start, z_end):
    ar = math.radians(angle_deg)
    rod = Part.makeCylinder(tie_rod_r, z_end - z_start,
                            App.Vector(tie_rod_pcd_r * math.cos(ar), tie_rod_pcd_r * math.sin(ar), z_start))
    return add_part(name, rod)

def make_stator_collar(name, angle_deg):
    ar = math.radians(angle_deg)
    collar = Part.makeCylinder(tie_rod_r + stator_mount_collar_t, stator_mount_z_span,
                               App.Vector(tie_rod_pcd_r * math.cos(ar), tie_rod_pcd_r * math.sin(ar), stator_z0))
    return add_part(name, collar)

def make_exhaust_port(name, z_center):
    ar = math.radians(exhaust_port_angle)
    dx = math.cos(ar); dy = math.sin(ar)
    start_r = liner_outer_radius
    outer_r = exhaust_port_bore_r + exhaust_port_wall
    outer = Part.makeCylinder(outer_r, exhaust_port_len, App.Vector(0, 0, 0))
    inner = Part.makeCylinder(exhaust_port_bore_r, exhaust_port_len, App.Vector(0, 0, 0))
    stub = outer.cut(inner)
    stub.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 90.0)
    stub.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 90.0)
    stub.translate(App.Vector(start_r * dx, start_r * dy, z_center))
    return add_part(name, stub)

# Build parts
make_end_plate("EndPlate_A", ep_A_z0, ep_A_z1)
make_end_plate("EndPlate_B", ep_B_z0, ep_B_z1)

for a in tie_rod_angles:
    make_tie_rod(f"TieRod_{int(a)}", a, tie_z0, tie_z1)

for i, a in enumerate(tie_rod_angles):
    make_stator_collar(f"StatorMount_Collar_{i}", a)

make_exhaust_port("ExhaustPort_A", exh_A_z)
make_exhaust_port("ExhaustPort_B", exh_B_z)

doc.recompute()
for o in doc.Objects:
    assert o.Shape.isValid() and not o.Shape.isNull(), f"{o.Name} invalid"
if App.GuiUp:
    import FreeCADGui as Gui
    Gui.SendMsgToActiveView("ViewFit")
os.makedirs("exports", exist_ok=True)
step_path = "exports/05_casing_exhaust.step"
Part.export(doc.Objects, step_path)
print(f"Exported STEP to {step_path}")
step_ok = os.path.exists(step_path) and os.path.getsize(step_path) > 0
all_valid = all((not o.Shape.isNull() and o.Shape.isValid()) for o in doc.Objects)
status = "[OK]" if (step_ok and all_valid) else "[WARN]"
print(f"{status} Casing/Exhaust STEP: exists={step_ok} size={os.path.getsize(step_path) if step_ok else 0} all_valid={all_valid}")