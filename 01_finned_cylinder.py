# 01_finned_cylinder.py
# Builds separate Liner and Finned_Barrel solids for the 3 kW coupled engine
import os
import sys

CAD_DIR = r"C:\CLERE Cad"
if CAD_DIR not in sys.path:
    sys.path.insert(0, CAD_DIR)
os.chdir(CAD_DIR)

import FreeCAD as App
import Part
import os

from params import PARAMS

# ── Extract parameters ──────────────────────────────────────────────
bore_diameter      = PARAMS["bore_diameter"]          # 56.0
liner_wall         = PARAMS["liner_wall"]             # 5.0
liner_length       = PARAMS.get("liner_length", 160.0)
fin_tip_diameter   = PARAMS["fin_tip_diameter"]       # 116.0
fin_thickness      = PARAMS["fin_thickness"]          # 2.5
fin_pitch          = PARAMS["fin_pitch"]              # 5.5
fin_zone_length    = PARAMS.get("fin_zone_length", 70.0)
spark_plug_thread_diameter = PARAMS["spark_plug_thread_diameter"]   # 14.0
spark_plug_bore_clearance  = PARAMS["spark_plug_bore_clearance"]    # 0.25
spark_plug_z_offset_from_outer = PARAMS["spark_plug_z_offset_from_outer"]  # 12.0

bore_radius        = bore_diameter / 2.0
liner_outer_radius = bore_radius + liner_wall
fin_tip_radius     = fin_tip_diameter / 2.0
base_radius        = liner_outer_radius

# Spark plug bore derived values
spark_bore_radius = spark_plug_thread_diameter / 2.0 + spark_plug_bore_clearance  # 7.25
spark_bore_z_local = liner_length - spark_plug_z_offset_from_outer  # 148.0

# ── Fin count & placement ───────────────────────────────────────────
# n = floor((fin_zone_length - fin_thickness) / fin_pitch) + 1
n_fins = int((fin_zone_length - fin_thickness) // fin_pitch) + 1
fin_span = (n_fins - 1) * fin_pitch + fin_thickness
margin   = (fin_zone_length - fin_span) / 2.0
zone_start = (liner_length - fin_zone_length) / 2.0 + PARAMS.get("fin_outward_shift_mm", 0.0)

fin_base_z = [zone_start + margin + i * fin_pitch for i in range(n_fins)]

# ── Create document ─────────────────────────────────────────────────
doc = App.newDocument("FinnedCylinder")

# ── LINER: simple tube ──────────────────────────────────────────────
liner_outer_cyl = Part.makeCylinder(liner_outer_radius, liner_length)
liner_inner_cyl = Part.makeCylinder(bore_radius, liner_length)
liner_shape = liner_outer_cyl.cut(liner_inner_cyl)  
assert liner_shape.isValid() and not liner_shape.isNull(), "Liner shape invalid"  

assert liner_shape.isValid() and not liner_shape.isNull(), "Liner shape invalid"

liner_obj = doc.addObject("Part::Feature", "Liner")
liner_obj.Shape = liner_shape
print(f"Liner: Volume={liner_shape.Volume:.2f} mm³, BBox={liner_shape.BoundBox}")

# ── BARREL: base cylinder + annular fins ────────────────────────────
barrel_base = Part.makeCylinder(base_radius, liner_length)

fins = []
for z in fin_base_z:
    fin_outer = Part.makeCylinder(fin_tip_radius, fin_thickness, App.Vector(0, 0, z))
    fin_inner = Part.makeCylinder(base_radius, fin_thickness, App.Vector(0, 0, z))
    fin = fin_outer.cut(fin_inner)
    fins.append(fin)

barrel_shape = barrel_base.fuse(fins[0])
for fin in fins[1:]:
    barrel_shape = barrel_shape.fuse(fin)

assert barrel_shape.isValid() and not barrel_shape.isNull(), "Barrel shape invalid"

barrel_obj = doc.addObject("Part::Feature", "Finned_Barrel")
barrel_obj.Shape = barrel_shape
print(f"Finned_Barrel: Volume={barrel_shape.Volume:.2f} mm³, BBox={barrel_shape.BoundBox}")

# ── Spark plug radial bores (through-bore at spark plug position) ─────
# Radial direction: +X for Cylinder_B (no rotation); −X for Cylinder_A (180° Y-rotation applied later).
# Local coordinates: z=0 inner end, z=liner_length outer end. Bore centre z = spark_bore_z_local.
spark_bore_radius = spark_plug_thread_diameter / 2.0 + spark_plug_bore_clearance  # 7.25
bore_axis_radius  = liner_outer_radius - spark_bore_radius  # 33 - 7.25 = 25.75
bore_cutter      = Part.makeCylinder(spark_bore_radius, 2.0 * liner_outer_radius + 20.0,
                                       App.Vector(bore_axis_radius, 0.0, spark_bore_z_local),
                                       App.Vector(1.0, 0.0, 0.0))

liner_shape = liner_shape.cut(bore_cutter)
barrel_shape = barrel_shape.cut(bore_cutter)

assert liner_shape.isValid() and not liner_shape.isNull(), "Liner bore cut invalid"
assert barrel_shape.isValid() and not barrel_shape.isNull(), "Barrel bore cut invalid"

# ── Spark Plug radial assemblies (fused cylinders along radial axis) ─────
def build_spark_plug_radial(axis_dir):
    out = _fuse(
        _cyl(spark_plug_body_radius, 10.0, App.Vector(axis_dir[0], 0.0, spark_bore_z_local),
              App.Vector(0, 0, 1), 360.0),
        _cyl(spark_plug_insulator_radius, 10.0, App.Vector(axis_dir[0], 0.0, spark_bore_z_local),
              App.Vector(0, 0, 1), 360.0),
        _cyl(spark_plug_electrode_radius, 5.0, App.Vector(axis_dir[0], 0.0, spark_bore_z_local),
              App.Vector(0, 0, 1), 360.0),
    )
    return out

sparkPlug_A_shape = build_spark_plug_radial(-App.Vector(1, 0, 0))   # Cylinder_A: radial along −X
sparkPlug_B_shape = build_spark_plug_radial(App.Vector(1, 0, 0))     # Cylinder_B: radial along +X

sparkPlug_A = doc.addObject("Part::Feature", "SparkPlug_A")
sparkPlug_A.Shape = sparkPlug_A_shape
print(f"SparkPlug_A: Vol={sparkPlug_A_Shape.Volume:.3f} mm³ BBox Z[{sparkPlug_A.Shape.BoundBox.ZMin:.1f},{sparkPlug_A.Shape.BoundBox.ZMax:.1f}]")

sparkPlug_B = doc.addObject("Part::Feature", "SparkPlug_B")
sparkPlug_B.Shape = sparkPlug_B_shape
print(f"SparkPlug_B: Vol={sparkPlug_B.Shape.Volume:.3f} mm³ BBox Z[{sparkPlug_B.Shape.BoundBox.ZMin:.1f},{sparkPlug_B.Shape.BoundBox.ZMax:.1f}]")

# ── Recompute document ──────────────────────────────────────────────
doc.recompute()

# ── Fit view if GUI is up ───────────────────────────────────────────
if App.GuiUp:
    import FreeCADGui as Gui
    Gui.SendMsgToActiveView("ViewFit")

# ── Export STEP with both parts ─────────────────────────────────────
os.makedirs("exports", exist_ok=True)
step_path = "exports/01_finned_cylinder.step"
Part.export([liner_obj, barrel_obj], step_path)
print(f"Exported STEP to {step_path}")

