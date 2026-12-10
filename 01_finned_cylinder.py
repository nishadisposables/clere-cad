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

bore_radius        = bore_diameter / 2.0
liner_outer_radius = bore_radius + liner_wall
fin_tip_radius     = fin_tip_diameter / 2.0
base_radius        = liner_outer_radius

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
