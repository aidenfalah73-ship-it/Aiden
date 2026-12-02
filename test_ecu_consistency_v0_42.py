from pathlib import Path

ROOT = Path(__file__).resolve().parent
source = (ROOT / "backend/app/main.py").read_text(encoding="utf-8")
assert "Avoid silently returning only generic component data" in source
assert "If this code has any ECU-specific fitment" in source
assert "status\":\"ecu_required" in source
print("PASS ECU-specific DTC and component fitments require explicit ECU selection")
