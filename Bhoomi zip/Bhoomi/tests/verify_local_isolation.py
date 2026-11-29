"""
Verification script for GET /terrain/local-isolation
Tests contrasting locations: Bagrakote (Terai Foothills) vs Gangtok (Mountain Ridge)
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)

locations = [
    ("Bagrakote (Terai Foothills)", 26.8850, 88.5650),
    ("Gangtok (Mountain Ridge)", 27.3314, 88.6138),
]

for name, lat, lon in locations:
    res = client.get(f"/terrain/local-isolation?lat={lat}&lon={lon}&name={name}&radius_km=5.0")
    print(f"=== {name} (Status: {res.status_code}) ===")
    data = res.json()
    tgt = data["target"]
    print(f"Window: {tgt['window_bounds']} | Local Thalweg: {tgt['local_thalweg_m']}m\n")
    print(f"{'Rank':<5} | {'Sector Name':<32} | {'Elev p10':<10} | {'Mean Slope':<11} | {'Steep %':<9} | {'Rise/Cutoff':<18} | {'Prediction'}")
    print("-" * 115)
    for s in data["sectors"]:
        print(
            f"{s['rank']:<5} | "
            f"{s['name']:<32} | "
            f"{s['elevation']['p10_valley_floor_m']:<10.1f} | "
            f"{s['slope']['mean_deg']:<6.1f} deg | "
            f"{s['slope']['steep_area_pct']:<7.1f}% | "
            f"{s['susceptibility']['critical_water_rise_display']:<18} | "
            f"[{s['bhoomi_prediction']}]"
        )
    print("\n")
