# params.py - Shared dimensions (mm) for 3 kW minimalist coupled linear engine
PARAMS = {
    # Cylinder / piston
    "bore_diameter": 56.0,
    "liner_wall": 5.0,
    "liner_length": 160.0,
    "fin_tip_diameter": 116.0,
    "fin_thickness": 2.5,
    "fin_pitch": 5.5,
    "fin_zone_length": 70.0,           # shortened for clean exhaust boss seat at outer end
    "fin_outward_shift_mm": 25.0,        # shift fins outward (axial) to clear exhaust port
    "piston_clearance_diametral": 0.15,
    "piston_length": 48.0,
    "stroke_length": 60.0,
    "shaft_diameter": 20.0,
    "shaft_length": 410.0,          # lengthened to reach pistons at ±174.5 mm
    # Central translator core (square cross-section, centred at Z = 0)
    "translator_length": 64.0,
    "translator_core_width": 28.0,
    # Ceramic thermal barrier (one on each side of the translator)
    "ceramic_barrier_length": 18.0,
    "ceramic_barrier_od": 28.0,
    # 4‑sided layered magnet stacks (3 layers × 4 axial pole segments)
    "magnet_layers": 3,
    "magnet_layer_thickness": 2.5,
    "magnet_air_gap": 1.2,
    "magnet_pole_segments": 4,
    "magnet_pole_gap": 1.5,
    # Positioning defaults (re‑calculated in script)
    "translator_center_z": 0.0,
    # Coupled alternating-stroke geometry (global Z, mm).  Engine is centred on
    # Z = 0.  Each cylinder's LOCAL z=0 is its inner (stator-facing) end and
    # local z=liner_length is its outer (casing/exhaust) end.
    #   Cylinder_A (-Z side): z_A_outer < z_A_inner < 0
    #   Cylinder_B (+Z side): 0 < z_B_inner < z_B_outer
    "cylinder_A_inner_z": -142.5,       # inner end of Cylinder_A (toward 0), moved outward to touch casing
    "cylinder_B_inner_z": 142.5,       # inner end of Cylinder_B (toward 0), moved outward to touch casing
    "stroke_offset": 0.0,               # rigid axial displacement of piston shaft
    "touch_clearance_mm": 0.25,         # crown-to-closed-end wall touch clearance
    # Outer casing & exhaust
    "casing_wall_thickness": 8.0,       # casing wall thickness (mm)
    "casing_inner_gap": 5.0,            # radial gap between fin tips and casing inner wall (mm)
    "casing_length_extend": 30.0,       # how far casing extends beyond outer cylinder ends (mm)
    "exhaust_port_diameter": 30.0,      # exhaust port inner diameter (mm)
    "exhaust_pipe_length": 80.0,        # exhaust pipe length from cylinder face (mm)
    "exhaust_pipe_wall": 4.0,           # exhaust pipe wall thickness (mm)
    "piston_center_offset": 141.0,
    # ── Lightweight 4‑rod frame & exhaust stubs ──────────────────────
    "end_plate_thickness": 10.0,                # thickness of each corner end plate
    "end_plate_hub_outer_r": 42.0,              # central hub radius (covers Ø66 liner OD)
    "end_plate_ear_radius": 11.0,               # radius of each corner lobe / boss
    "end_plate_web_thickness": 8.0,             # thickness of ribs between hub and ears
    "tie_rod_pcd_radius": 72.0,                 # pitch‑circle radius to rod centres (mm);
                                                  # 58 mm fin‑tip + 6 mm rod + 8 mm clearance
    "tie_rod_radius": 6.0,                      # Ø12 mm tie rods (high stiffness‑to‑weight)
    "tie_rod_angles_deg": [45.0, 135.0, 225.0, 315.0],
    "stator_mount_z_span": 40.0,                # axial height of mounting collars near Z = 0
    "stator_mount_collar_thickness": 6.0,       # radial thickness of clamp collars around each tie rod
    "stator_mount_arm_thickness": 6.0,          # thickness of bracket arms bridging tie rods to stator
    # Exhaust port (BDC blowdown placement) — params override; otherwise computed from BDC crown + port radius.
    # Legacy keys kept for backward compatibility; ignored when *_bdc_mode is True (default).
    "exhaust_port_bore_radius": 11.0,           # Ø22 mm practical exhaust bore
    "exhaust_port_wall_thickness": 3.5,         # Ø29 mm OD stub wall thickness
    "exhaust_port_length": 26.0,                # short engine-style exhaust stub protruding radially
    "exhaust_port_angle_deg": 0.0,              # pointing along +X (between 45° & 315° rods)
    "exhaust_port_axial_offset_from_outer": 18.0,
    # ── Spark plug (radial, wall-mounted near outer combustion zone) ─────
    "spark_plug_thread_diameter": 14.0,          # M14-style plug body Ø (mm)
    "spark_plug_bore_clearance": 0.25,           # radial clearance; bore Ø = thread Ø + 2×clearance
    "spark_plug_z_offset_from_outer": 12.0,      # bore centre distance inboard of cylinder outer face (mm)
    "spark_plug_angle_deg": 0.0,                 # radial direction (0° = +X; Cylinder_A mirrors to −X via 180° Y-rotation)
    "spark_plug_body_radius": 7.0,               # plug body radius = threadØ/2 (mm)
    "spark_plug_insulator_radius": 4.0,
    "spark_plug_electrode_radius": 1.2,
    "spark_plug_electrode_tip_radius": 23.0,     # radial tip position protruding into bore (mm)
    "spark_plug_outer_radius": 50.0,             # outer end of plug body/terminal stack (mm)
    # Ignition timing
    "ignition_lead_mm": 3.0,
  # legacy (TDC-side); used only if *_bdc_mode=False
    # --- BDC (inner-end) blowdown port placement (valveless 2-stroke style) ---
    "exhaust_port_bdc_mode": True,              # True = compute port Z from BDC crown; False = use *_axial_offset_from_outer
    "exhaust_port_bdc_clearance": 14.0,         # axial offset outboard of BDC crown (= bore_r + wall_t + 0.0)
    "exhaust_port_A_z": None,                   # explicit override (global Z, mm); None = auto-compute
    "exhaust_port_B_z": None,                   # explicit override (global Z, mm); None = auto-compute
    # ── Derived defaults (re‑computed in scripts) ─────────────────────
    "stator_air_gap": 1.5,
    "coil_radial_thickness": 14.0,
    "coil_width": 34.0,
    "coil_axial_segments": 6,
    "stator_total_length": 118.0,
    "back_iron_thickness": 6.0,
}
