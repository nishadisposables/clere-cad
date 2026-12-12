# CLERE 3 kW Coupled Linear Engine — Engineering Analysis

Version-controlled record of the 3 kW performance, electromagnetic, and compactness sizing analysis for the CLERE (Coupled Linear Engine) design.

All dimensional values are in millimetres (mm). The single source of truth for all dimensions is `params.py` in the repository root.

---

## 1. End-to-End Physical Envelope (Current Baseline)

| Quantity | Value |
|---|---|
| Overall outer end-plate to end-plate length | `625.0 mm` (±312.5 mm from generator centre plane) |
| Inner end-plate span | `610.0 mm` |
| Central stator & casing active length | `118.0 mm` (−59.0 mm to +59.0 mm) |
| Twin opposed finned cylinders | `160.0 mm` each (Z = ±142.5 mm inner face to ±302.5 mm outer face), capped by `10.0 mm` end plates |
| Radial envelope | `Ø144.0 mm` tie-rod pitch circle (R72.0 mm); ~`Ø166–170 mm` outer casing/end-plate diameter |

Notes:
- The engine is centred on the Z = 0 plane.
- Cylinder A inner end at Z = −142.5 mm; cylinder B inner end at Z = +142.5 mm.
- Twin cylinders extend from ±142.5 mm to ±302.5 mm (160.0 mm each).
- Tie-rod pitch circle radius = 72.0 mm (Ø144.0 mm), consistent with 4 tie rods at 45°, 135°, 225°, 315°.
- Outer casing/end-plate diameter ranges ~Ø166–170 mm due to end-plate ear lobes and casing walls.

---

## 2. Thermodynamic Output Analysis (3 kW Target)

Twin `Ø56.0 mm` bore × `60.0 mm` stroke cylinders:

- Swept volume per cylinder: `V_d,cyl = (π/4) × (Ø56.0/2)² × 60.0 = 147.8 cm³` (0.1478 dm³)
- Total displacement: `V_d,total = 2 × 147.8 = 295.6 cm³ = 2.956e-4 m³`

Operating conditions (two-stroke, ideal/ethanol-hydrogen):
- Cycle frequency: 30–40 Hz (1,800–2,400 cycles/min)
- Indicated mean pressure: 3.5–4.5 bar
- Two-stroke indicated power: `P_ind = IMEP × V_d,total × f`
  - At mid-range: IMEP ≈ 4.0 bar = 4.0e5 Pa; V_d,total ≈ 2.956e-4 m³; f ≈ 35 Hz
  - `P_ind ≈ 4.0e5 × 2.956e-4 × 35 ≈ 4.14 kW`

Mechanical-to-electrical conversion efficiency:
- At 85–90% efficiency, net continuous electrical output:
  - `P_net ≈ 0.85–0.90 × 4.14 ≈ 3.52–3.73 kW`

Result: the design has a healthy margin above the 3.0 kW target (≈3.5–3.7 kW net continuous output).

---

## 3. Electromagnetic Analysis (4-Sided PM Linear Generator)

Translator (4-sided, inside the 6-segment stator):

- Translator core: `28.0 mm × 64.0 mm` (square cross-section, 4 poles)
- Magnet stacks: 3 layers × 2.5 mm = 7.5 mm thickness across 4 poles
- Stator: 118.0 mm length, 6 axial segments, coil window `14.0 × 34.0 mm`, air gap 1.50 mm

Active 4-sided air-gap shear area:
- `A = 4 × (28.0 mm × 64.0 mm) = 4 × 1792 mm² = 7168 mm² = 0.00717 m²`

Mean piston velocity (stroke = 60 mm = 0.06 m, f = 35 Hz):
- `v_mean = 2 × stroke × f = 2 × 0.06 × 35 = 4.2 m/s`
- Peak velocity ≈ `2 × stroke × f / π ≈ 6.6 m/s`

Average thrust force required for 3.0 kW:
- `F_avg = P_net / v_mean ≈ 3000 W / 4.2 m/s ≈ 714 N`

Average magnetic shear stress:
- `τ_avg = F_avg / A = 714 N / 0.00717 m² ≈ 99.6 kPa`

Thermal design note:
- ~100 kPa shear stress is high for passive cooling; active forced-air or liquid cooling on the stator back-iron is recommended.
- Use high-temperature NdFeB grades (N42SH / N48H) to prevent thermal demagnetization.

---

## 4. Compactness Optimization Roadmap (~510–530 mm Target, Saving ~95–115 mm)

Because the 4-sided rectangular translator provides ~2× the active flux perimeter of a flat two-sided linear alternator, overall length can be shortened from 625.0 mm to ~510–530 mm (~16–18% reduction) without losing 3 kW capability. Changes are made in `params.py`:

1. **Stator & Translator (−25 to −35 mm):**
   - Widen square translator core from 28 mm to 34–36 mm (still within Ø144 mm tie-rod PCD)
   - Shorten magnet stack from 64 mm to 48–50 mm
   - Stator length from 118.0 mm to 90–95 mm
   - Preserves ~6720 mm² air-gap area.

2. **Stator-to-Cylinder Buffer (−45 to −49 mm):**
   - Reduce the 83.5 mm axial gap per side (Z = ±59.0 to ±142.5 mm)
   - Move cylinder inner faces to ±118.0 or ±120.0 mm
   - Maintains 11–13 mm thermal air clearance beyond the 30 mm half-stroke + 18 mm ceramic barrier.

3. **Cylinder Barrel Overhang (−20 to −30 mm):**
   - Trim each barrel from 160.0 mm to 145.0–150.0 mm
   - Adjust fin zone and exhaust port Z proportionally.

---

## 5. Parametric Workflow Note

`C:\CLERE Cad\params.py` is the single source of truth. Editing any dimension in `params.py` and running `build_all.py` automatically updates all 3D STEP models, clearance checks, and 2D drawing sheets. All TechDraw dimension callouts are bound to `params.py` values (no pixel-derived numbers).
