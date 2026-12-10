import FreeCAD as App
import Part
from params import PARAMS

def _cyl(r, z0, z1):
    """Return a cylindrical solid from z0 to z1 along Z axis (r = radius)."""
    return Part.makeCylinder(r, z1 - z0, App.Vector(0, 0, z0), App.Vector(0, 0, 1), 360.0)

def _fuse(s1, s2, s3):
    out = s1
    for s in (s2, s3):
        out = out.fuse(s)
    return out

def build_spark_plug_A():
    # Cylinder_A outer face at z = -302.5 mm
    # Outboard body: r=6.5 from -311.0 to -303.5 (~8.5 mm outward from face)
    # Insulator:    r=4.0 from -303.5 to -302.5
    # Electrode:    r=1.2 from -303.0 to -302.5 (flush with cylinder face, no piston collision)
    spA = _fuse(
        _cyl(6.5, -311.0, -303.5),
        _cyl(4.0, -303.5, -302.5),
        _cyl(1.2, -303.0, -302.5)
    )
    return spA

def build_spark_plug_B():
    # Cylinder_B outer face at z = +302.5 mm
    # Outboard body: r=6.5 from 303.5 to 311.0
    # Insulator:    r=4.0 from 302.5 to 303.5
    # Electrode:    r=1.2 from 302.5 to 303.0 (flush with cylinder face, no piston collision)
    spB = _fuse(
        _cyl(6.5, 303.5, 311.0),
        _cyl(4.0, 302.5, 303.5),
        _cyl(1.2, 302.5, 303.0)
    )
    return spB

# Direct script execution (no __name__ guard - must run via FreeCADCmd.exe)
spA = build_spark_plug_A()
spB = build_spark_plug_B()
print(f"SparkPlug_A: Vol={spA.Volume:.3f} mm^3 BBox Z[{spA.BoundBox.ZMin:.1f},{spA.BoundBox.ZMax:.1f}]")
print(f"SparkPlug_B: Vol={spB.Volume:.3f} mm^3 BBox Z[{spB.BoundBox.ZMin:.1f},{spB.BoundBox.ZMax:.1f}]")
print("Ignition plug shapes built successfully.")
