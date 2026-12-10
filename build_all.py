# build_all.py — Master Build & Verification Runner for CLERE CAD.
# Runnable headless via: FreeCADCmd.exe build_all.py
# Runs the dependency-ordered pipeline; stops at any failure; prints summary table.
#
# Dependency order:
#   01_finned_cylinder.py
#   02_piston_shaft.py
#   03_stator_coils.py
#   05_casing_exhaust.py
#   04_full_assembly.py
#   06_presentation_motion.py   (headless containment + limit verification)
#   verify.py                   (param sanity + stroke-extreme / exhaust-port audit)

import subprocess
from pathlib import Path

SCRIPT_DIR = Path(r"C:\CLERE Cad")
FREECAD_CMD = r"C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe"
SCRIPTS = [
    SCRIPT_DIR / "01_finned_cylinder.py",
    SCRIPT_DIR / "02_piston_shaft.py",
    SCRIPT_DIR / "03_stator_coils.py",
    SCRIPT_DIR / "05_casing_exhaust.py",
    SCRIPT_DIR / "04_full_assembly.py",
    SCRIPT_DIR / "06_presentation_motion.py",
    SCRIPT_DIR / "verify.py",
    SCRIPT_DIR / "09_techdraw_sheets.py",
]

SUCCESS_MARKERS = ("Step File Name", "Export done", "[OK]")

print("=" * 60)
print("CLERE CAD — Master Build & Verification Runner")
print("=" * 60)
print(f"FreeCADCmd: {FREECAD_CMD}")
print(f"Scripts dir: {SCRIPT_DIR}\n")

results = []
abort = False

for i, script in enumerate(SCRIPTS, 1):
    print(f"[{i}/{len(SCRIPTS)}] Running {script.name} ...")
    result = subprocess.run([FREECAD_CMD, str(script)], capture_output=True, text=True)
    # Echo last meaningful lines
    lines = result.stdout.splitlines()
    tail = [ln for ln in lines if ln.strip()][-6:] if lines else []
    for ln in tail:
        print("   ", ln)
    ok = bool(result.stdout and any(m in result.stdout for m in SUCCESS_MARKERS))
    if not ok:
        ok = (result.returncode == 0)
    results.append((script.name, ok, result.returncode))
    if not ok:
        print(f"   !!! FAILED (exit code {result.returncode}) !!!")
        print("   stdout:", result.stdout[-400:])
        print("   stderr:", result.stderr[-400:])
        abort = True
        break

print("\n" + "=" * 60)
print("BUILD SUMMARY")
print("=" * 60)
all_passed = True
for name, ok, rc in results:
    status = "[PASS]" if ok else "[FAIL]"
    if not ok:
        all_passed = False
    step_path = SCRIPT_DIR / "exports" / f"{Path(name).stem}.step"
    size_kb = ""
    if step_path.exists() and step_path.stat().st_size > 0:
        size_kb = f" size={step_path.stat().st_size // 1024} KB"
    print(f"{status} {name}{size_kb} exit={rc}")

print("\n" + ("ALL STAGES PASSED" if (results and all_passed and not abort) else "STOP ON FAILURE — see above"))

# --- Drawing-file verification ---
drawings_dir = SCRIPT_DIR / "exports" / "drawings"
expected_drawings = [
    "Sheet_01_Full_Assembly.pdf", "Sheet_01_Full_Assembly.svg", "Sheet_01_Full_Assembly.dxf",
    "Sheet_02_Finned_Cylinder.pdf", "Sheet_02_Finned_Cylinder.svg", "Sheet_02_Finned_Cylinder.dxf",
    "Sheet_03_Piston_Shaft_Translator.pdf", "Sheet_03_Piston_Shaft_Translator.svg", "Sheet_03_Piston_Shaft_Translator.dxf",
    "Sheet_04_Stator_Casing_Exhaust.pdf", "Sheet_04_Stator_Casing_Exhaust.svg", "Sheet_04_Stator_Casing_Exhaust.dxf",
]
missing = [f for f in expected_drawings if not (drawings_dir / f).exists() or (drawings_dir / f).stat().st_size == 0]
if missing:
    print(f"\n!!! MISSING OR EMPTY DRAWINGS: {missing} !!!")
    all_passed = False
else:
    print("\nAll 12 TechDraw drawing files present and non-empty.")
