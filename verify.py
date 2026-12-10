import sys
sys.path.insert(0, r'C:\CLERE Cad')
from params import PARAMS

shaft_len = PARAMS["shaft_length"]
piston_len = PARAMS["piston_length"]
liner_len = PARAMS["liner_length"]
cylinder_A_inner = PARAMS["cylinder_A_inner_z"]
cylinder_B_inner = PARAMS["cylinder_B_inner_z"]
touch = PARAMS["touch_clearance_mm"]

cylinder_A_outer = cylinder_A_inner - liner_len
cylinder_B_outer = cylinder_B_inner + liner_len

half_piston = piston_len / 2.0
z_A_mid = (cylinder_A_outer + cylinder_A_inner) / 2.0
z_B_mid = (cylinder_B_inner + cylinder_B_outer) / 2.0
crown_a = z_A_mid - half_piston
crown_b = z_B_mid + half_piston

z_A_end = cylinder_A_outer + touch
z_B_end = cylinder_B_outer - touch
disp_left = z_A_end - crown_a
disp_right = z_B_end - crown_b
print(f'shaft_len={shaft_len}')
print(f'piston_len={piston_len}')
print(f'crown_a={crown_a} crown_b={crown_b}')
print(f'cylinder_A_outer={cylinder_A_outer} cylinder_B_outer={cylinder_B_outer}')
print(f'z_A_end={z_A_end} z_B_end={z_B_end}')
print(f'disp_left={disp_left} disp_right={disp_right}')
inner_face_A = cylinder_A_inner - touch
inner_face_B = cylinder_B_inner + touch
dz_upper_A = (inner_face_A - (crown_a + piston_len))
dz_lower_B = (inner_face_B - (crown_b - piston_len))
print(f'dz_upper_A (piston A toe vs inner face)={dz_upper_A}')
print(f'dz_lower_B (piston B toe vs inner face)={dz_lower_B}')