import FreeCAD as App
import Part
from params import PARAMS

body_r   = PARAMS['spark_plug_body_radius']
ins_r    = PARAMS['spark_plug_insulator_radius']
elec_r   = PARAMS['spark_plug_electrode_radius']
elec_tip = PARAMS['spark_plug_electrode_tip_radius']

liner_len  = PARAMS['liner_length']
zB = PARAMS['cylinder_B_inner_z'] + liner_len - PARAMS['spark_plug_z_offset_from_outer']
zA = PARAMS['cylinder_A_inner_z'] - (liner_len - PARAMS['spark_plug_z_offset_from_outer'])
outer_r = PARAMS['bore_diameter'] / 2.0 + PARAMS['liner_wall']
bore_r  = PARAMS['spark_plug_thread_diameter'] / 2.0 + PARAMS['spark_plug_bore_clearance']
bore_axis_x = outer_r - bore_r

def _mk_rad_cyl(r, length, x0, z, dirx):
    return Part.makeCylinder(r, length, App.Vector(x0, 0.0, z),
                             App.Vector(dirx, 0.0, 0.0), 360.0)

def _build(side):
    z = zB if side > 0 else zA
    x0 = bore_axis_x * side
    tip = elec_tip * side
    elen = abs(x0 - tip) * 2.0
    ebeg = tip + side * (elen / 2.0)
    elec = _mk_rad_cyl(elec_r, elen, ebeg, z, side)
    b0 = (x0 - bore_r) * side
    b1 = (x0 + bore_r) * side
    ilen = abs(b1 - b0)
    ibeg = (b0 + b1) / 2.0
    ins = _mk_rad_cyl(ins_r, ilen, z, ibeg, side)
    body = _mk_rad_cyl(body_r, ilen, z, ibeg, side)
    return elec.fuse(ins).fuse(body)

def build_spark_plug_A():
    return _build(-1)

def build_spark_plug_B():
    return _build(+1)

spA = build_spark_plug_A()
spB = build_spark_plug_B()
print("Radial spark plugs built successfully.")
