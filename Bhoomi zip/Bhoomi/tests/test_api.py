"""
BHOOMI API & Terrain Query Integration Test Suite
Phase 5: Downstream Integration Verification (ANDHERA RADAR & FLOODWATCH AI)

Tests:
1. /health returns 200 OK and matches 5040x7200 grid dimensions and EPSG:4326 CRS.
2. /terrain/point with known Teesta corridor settlements:
   - Siliguri plains (26.72°N, 88.42°E) returns elevation < 150m.
   - Gangtok mountain valley (27.33°N, 88.61°E) returns mid-hills elevation (>1500m) and moderate slope.
3. /terrain/batch with multiple locations returns relative relief profiles.
4. Out-of-bounds coordinates return clean HTTP 400 with CoordinateOutOfBounds error.
5. Invalid parameters return clean HTTP 422 validation errors.
"""

from __future__ import annotations
import unittest
from pathlib import Path
import sys

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)


class TestBhoomiTerrainAPI(unittest.TestCase):
    """Integration test suite for BHOOMI REST endpoints."""

    def test_01_health_endpoint_metadata_and_dimensions(self):
        """Verifies /health endpoint returns 200 OK, 5040x7200 grid, and EPSG:4326 CRS."""
        response = client.get("/health")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertEqual(data["module"], "BHOOMI")
        self.assertEqual(data["status"], "healthy")

        grid = data["raster_grid"]
        self.assertEqual(grid["dimensions"]["width_columns"], 5040)
        self.assertEqual(grid["dimensions"]["height_rows"], 7200)
        self.assertEqual(grid["dimensions"]["total_cells"], 36288000)
        self.assertEqual(grid["crs"], "EPSG:4326")

        bbox = grid["bounding_box_wgs84"]
        self.assertAlmostEqual(bbox["west_lon"], 87.70, places=2)
        self.assertAlmostEqual(bbox["east_lon"], 89.10, places=2)
        self.assertAlmostEqual(bbox["south_lat"], 26.10, places=2)
        self.assertAlmostEqual(bbox["north_lat"], 28.10, places=2)

    def test_02_point_query_known_plains_siliguri(self):
        """Siliguri (26.72°N, 88.42°E) must be classified as Low-lying plains (<150m)."""
        response = client.get("/terrain/point?lat=26.72&lon=88.42&name=Siliguri")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertEqual(data["name"], "Siliguri")
        self.assertTrue(data["valid"])

        elev = data["elevation"]
        self.assertLess(elev["value_m"], 150.0)
        self.assertGreater(elev["value_m"], 50.0)
        self.assertEqual(elev["zone"], "Low-lying plains (< 150m)")
        self.assertEqual(elev["unit"], "metres")

        slope = data["slope"]
        self.assertGreaterEqual(slope["value_deg"], 0.0)
        self.assertEqual(slope["unit"], "degrees")

        # Context and indicators
        self.assertIn("local_relief_context", data)
        self.assertIn("terrain_indicators", data)
        self.assertFalse(data["terrain_indicators"]["is_steep_corridor"])

    def test_03_point_query_known_mountains_gangtok(self):
        """Gangtok (27.33°N, 88.61°E) must be classified as Mid-hills (600m-2000m) with high slope."""
        response = client.get("/terrain/point?lat=27.33&lon=88.61&name=Gangtok")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertEqual(data["name"], "Gangtok")
        self.assertTrue(data["valid"])

        elev = data["elevation"]
        self.assertGreaterEqual(elev["value_m"], 1400.0)
        self.assertLessEqual(elev["value_m"], 1800.0)
        self.assertEqual(elev["zone"], "Mid-hills (600m - 2000m)")

        slope = data["slope"]
        self.assertGreater(slope["value_deg"], 10.0)

    def test_04_point_query_out_of_bounds_returns_400(self):
        """Querying outside the Teesta corridor must return clean 400 Bad Request."""
        # Latitude 30.0°N is well north of study area (max 28.10°N)
        response = client.get("/terrain/point?lat=30.0&lon=88.50")
        self.assertEqual(response.status_code, 400)

        data = response.json()
        self.assertIn("detail", data)
        detail = data["detail"]
        self.assertEqual(detail["error"], "CoordinateOutOfBounds")
        self.assertIn("corridor_bounds_wgs84", detail)

    def test_05_point_query_missing_parameters_returns_422(self):
        """Omitting required query parameters must return HTTP 422 Unprocessable Entity."""
        response = client.get("/terrain/point?lat=27.0")
        self.assertEqual(response.status_code, 422)

    def test_06_batch_query_comparative_relief(self):
        """POST /terrain/batch must evaluate multiple coordinates and relative elevation deltas."""
        payload = {
            "points": [
                {"name": "Siliguri Plains", "lat": 26.72, "lon": 88.42},
                {"name": "Kalimpong Foothills", "lat": 27.06, "lon": 88.47},
                {"name": "Gangtok Gorge", "lat": 27.33, "lon": 88.61},
            ],
            "window_radius": 8,
        }

        response = client.post("/terrain/batch", json=payload)
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertEqual(data["total_queried"], 3)
        self.assertEqual(data["successful_queries"], 3)
        self.assertEqual(len(data["results"]), 3)

        rel = data["relative_elevation_analysis"]
        self.assertEqual(rel["lowest_point"]["name"], "Siliguri Plains")
        self.assertEqual(rel["highest_point"]["name"], "Gangtok Gorge")
        self.assertGreater(rel["elevation_span_m"], 1000.0)

        deltas = rel["relative_height_above_minimum_m"]
        self.assertEqual(deltas["Siliguri Plains"], 0.0)
        self.assertGreater(deltas["Gangtok Gorge"], 1000.0)

    def test_07_batch_query_empty_list_returns_400(self):
        """POST /terrain/batch with empty points list must return HTTP 400."""
        response = client.post("/terrain/batch", json={"points": []})
        self.assertEqual(response.status_code, 400)

    def test_08_simulator_dashboard_html(self):
        """GET / and GET /simulator must return the tactical Leaflet command map HTML page."""
        for path in ["/", "/simulator"]:
            response = client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertIn("text/html", response.headers.get("content-type", ""))
            content = response.text
            self.assertIn("BHOOMI", content)
            self.assertIn("DEM Water-Level Rise Sensitivity (Elevation-Only Simulation)", content)
            self.assertIn("leaflet.js", content)
            self.assertIn('id="map"', content)

    def test_09_simulation_grid_endpoint(self):
        """GET /simulation/grid must return the 504x720 downsampled grid, sectors, 10 landmarks, and arrays."""
        response = client.get("/simulation/grid")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertIn("grid_meta", data)
        self.assertIn("sectors", data)
        self.assertIn("landmarks", data)
        self.assertIn("arrays", data)

        meta = data["grid_meta"]
        self.assertEqual(meta["width"], 504)
        self.assertEqual(meta["height"], 720)
        self.assertEqual(meta["total_cells"], 362880)
        self.assertEqual(meta["crs"], "EPSG:4326")
        self.assertAlmostEqual(meta["bounding_box"]["west_lon"], 87.70, places=2)
        self.assertAlmostEqual(meta["bounding_box"]["east_lon"], 89.10, places=2)
        self.assertIn("bounds_leaflet", meta)
        self.assertEqual(meta["bounds_leaflet"], [[26.10, 87.70], [28.10, 89.10]])

        # Sector validation
        sectors = data["sectors"]
        self.assertEqual(len(sectors), 5)
        sec_names = [s["name"] for s in sectors]
        self.assertIn("Full Teesta Corridor", sec_names)
        self.assertIn("North Sikkim / Mangan", sec_names)
        self.assertIn("Gangtok & Rangpo Gorge", sec_names)
        self.assertIn("Kalimpong & Sevoke", sec_names)
        self.assertIn("Siliguri & Jalpaiguri Plains", sec_names)

        # 10 Reference settlements validation
        landmarks = data["landmarks"]
        self.assertEqual(len(landmarks), 10)
        names = [lm["name"] for lm in landmarks]
        self.assertIn("Siliguri", names)
        self.assertIn("Gangtok", names)
        self.assertIn("Kalimpong Ridge", names)
        self.assertIn("Sevoke Gorge", names)
        self.assertIn("Jalpaiguri Plains", names)
        self.assertIn("Bagrakote", names)
        self.assertIn("Teesta Bazar", names)
        self.assertIn("Rangpo", names)
        self.assertIn("Singtam", names)
        self.assertIn("Mangan", names)

        # Arrays validation
        arrays = data["arrays"]
        self.assertIn("elevation", arrays)
        self.assertIn("slope", arrays)
        self.assertIn("valley_diff", arrays)
        self.assertEqual(len(arrays["elevation"]), 362880)
        self.assertEqual(len(arrays["slope"]), 362880)
        self.assertEqual(len(arrays["valley_diff"]), 362880)

    def test_10_isolation_ranking_endpoint(self):
        """GET /terrain/isolation-ranking must return deterministic 5-zone sequence from actual DEM rasters."""
        response = client.get("/terrain/isolation-ranking")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertIn("metadata", data)
        self.assertIn("isolation_sequence", data)

        meta = data["metadata"]
        self.assertEqual(meta["crs"], "EPSG:4326")
        self.assertEqual(meta["total_zones_analyzed"], 5)

        zones = data["isolation_sequence"]
        self.assertEqual(len(zones), 5)

        # Verify ascending isolation ranks 1 to 5
        ranks = [z["isolation_rank"] for z in zones]
        self.assertEqual(ranks, [1, 2, 3, 4, 5])

        # Zone 1 (Lower Plains): Rank 1 Earliest, isolated_likely, low elevation
        z1 = zones[0]
        self.assertEqual(z1["isolation_rank"], 1)
        self.assertEqual(z1["isolation_stage"], "1st — Earliest")
        self.assertEqual(z1["bhoomi_prediction"], "isolated_likely")
        self.assertLess(z1["elevation"]["min_m"], 100.0)
        self.assertEqual(z1["susceptibility_percentages"]["low_lying_under_150m_pct"], 100.0)

        # Zone 2 (Terai Fan / Sevoke Mouth): Rank 2 Early
        z2 = zones[1]
        self.assertEqual(z2["isolation_rank"], 2)
        self.assertEqual(z2["bhoomi_prediction"], "isolated_likely")

        # Zone 3 (Confined Valley Bottlenecks): Rank 3 High, high slope
        z3 = zones[2]
        self.assertEqual(z3["isolation_rank"], 3)
        self.assertEqual(z3["bhoomi_prediction"], "isolated_likely")
        self.assertGreater(z3["slope"]["mean_deg"], 20.0)
        self.assertGreater(z3["susceptibility_percentages"]["steep_slope_ge_25_pct"], 40.0)

        # Zone 4 (Alpine Valleys): Rank 4 Conditional
        z4 = zones[3]
        self.assertEqual(z4["isolation_rank"], 4)
        self.assertEqual(z4["bhoomi_prediction"], "isolated_likely")
        self.assertGreater(z4["elevation"]["mean_m"], 2000.0)

        # Zone 5 (Broad Mid-Hill Ridges): Rank 5 Last / Safest, terrain_safe
        z5 = zones[4]
        self.assertEqual(z5["isolation_rank"], 5)
        self.assertEqual(z5["isolation_stage"], "5th — Last / Safest")
        self.assertEqual(z5["bhoomi_prediction"], "terrain_safe")
        self.assertGreater(z5["elevation"]["mean_m"], 1000.0)

    def test_11_local_isolation_endpoint(self):
        """GET /terrain/local-isolation must return dynamic 9-sector local isolation rankings."""
        # 1. Test Bagrakote (Terai Foothills)
        response = client.get("/terrain/local-isolation?lat=26.8850&lon=88.5650&name=Bagrakote&radius_km=5.0")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertIn("target", data)
        self.assertIn("sectors", data)

        tgt = data["target"]
        self.assertEqual(tgt["name"], "Bagrakote")
        self.assertEqual(tgt["radius_km"], 5.0)
        self.assertIn("local_thalweg_m", tgt)
        self.assertIn("window_bounds", tgt)

        sectors = data["sectors"]
        self.assertEqual(len(sectors), 9)

        # Ranks 1 to 9
        ranks = [s["rank"] for s in sectors]
        self.assertEqual(ranks, list(range(1, 10)))

        # Each sector must have required structure
        for s in sectors:
            self.assertIn("code", s)
            self.assertIn("name", s)
            self.assertIn("bounds", s)
            self.assertEqual(len(s["bounds"]), 2)
            self.assertIn("elevation", s)
            self.assertIn("slope", s)
            self.assertIn("susceptibility", s)
            self.assertIn("bhoomi_prediction", s)
            self.assertIn(s["bhoomi_prediction"], ["ISOLATED LIKELY", "TERRAIN SAFE"])
            self.assertIn("isolation_mechanism", s)

        # 2. Test Out of Bounds returns 400
        oob_response = client.get("/terrain/local-isolation?lat=31.0&lon=88.50")
        self.assertEqual(oob_response.status_code, 400)

    def test_12_transect_endpoint_valid_cross_section(self):
        """GET /terrain/transect must sample bare-earth cross-section profile and relief metrics."""
        response = client.get(
            "/terrain/transect?lat1=26.878&lon1=88.460&lat2=26.892&lon2=88.485&samples=120"
        )
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertIn("transect_summary", data)
        self.assertIn("profile", data)

        sum_data = data["transect_summary"]
        self.assertGreater(sum_data["total_distance_km"], 1.0)
        self.assertEqual(sum_data["samples_count"], 120)
        self.assertGreater(sum_data["min_elevation_m"], 0.0)
        self.assertGreater(sum_data["max_elevation_m"], sum_data["min_elevation_m"])
        self.assertAlmostEqual(
            sum_data["relief_amplitude_m"],
            sum_data["max_elevation_m"] - sum_data["min_elevation_m"],
            places=1,
        )
        self.assertEqual(sum_data["thalweg_elevation_m"], sum_data["min_elevation_m"])
        self.assertGreater(sum_data["mean_slope_deg"], 0.0)

        profile = data["profile"]
        self.assertEqual(len(profile), 120)

        first_pt = profile[0]
        self.assertEqual(first_pt["distance_km"], 0.0)
        self.assertIn("elevation_m", first_pt)
        self.assertIn("slope_deg", first_pt)
        self.assertIn("lat", first_pt)
        self.assertIn("lon", first_pt)

        last_pt = profile[-1]
        self.assertAlmostEqual(last_pt["distance_km"], sum_data["total_distance_km"], places=2)

    def test_13_transect_endpoint_out_of_bounds_returns_400(self):
        """GET /terrain/transect outside Teesta bounding box must return HTTP 400."""
        response = client.get(
            "/terrain/transect?lat1=32.0&lon1=88.460&lat2=26.892&lon2=88.485&samples=120"
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertEqual(data["detail"]["error"], "CoordinateOutOfBounds")

    def test_14_export_geojson_rfc7946_spec(self):
        """GET /terrain/export-geojson must return standard RFC-7946 FeatureCollection of 10 settlements."""
        response = client.get("/terrain/export-geojson")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertEqual(data["type"], "FeatureCollection")
        self.assertEqual(data["name"], "BHOOMI_Teesta_Corridor_Settlements")
        self.assertIn("metadata", data)
        self.assertIn("features", data)

        features = data["features"]
        self.assertEqual(len(features), 10)

        expected_settlements = {
            "Jalpaiguri Plains",
            "Siliguri",
            "Sevoke Gorge",
            "Bagrakote",
            "Teesta Bazar",
            "Kalimpong Ridge",
            "Rangpo",
            "Singtam",
            "Gangtok",
            "Mangan",
        }
        found_names = set()

        for feat in features:
            self.assertEqual(feat["type"], "Feature")
            self.assertEqual(feat["geometry"]["type"], "Point")
            coords = feat["geometry"]["coordinates"]
            self.assertEqual(len(coords), 2)
            # Longitude first, then latitude in GeoJSON
            self.assertTrue(87.70 <= coords[0] <= 89.10)
            self.assertTrue(26.10 <= coords[1] <= 28.10)

            props = feat["properties"]
            found_names.add(props["name"])
            self.assertIn("elevation_m", props)
            self.assertIn("slope_deg", props)
            self.assertIn("elevation_zone", props)
            self.assertIn("slope_regime", props)
            self.assertIn("local_relief_m", props)
            self.assertIn("local_thalweg_m", props)
            self.assertIn("height_above_thalweg_m", props)
            self.assertIn("critical_water_rise_display", props)
            self.assertIn("local_isolation_rank", props)
            self.assertIn("isolation_stage", props)
            self.assertIn("bhoomi_prediction", props)
            self.assertIn(props["bhoomi_prediction"], ["isolated_likely", "terrain_safe"])
            self.assertIn("isolation_mechanism", props)
            self.assertEqual(props["source"], "BHOOMI SRTM 30m Bare-Earth DEM & Metric Slope")

        self.assertEqual(found_names, expected_settlements)

    def test_15_export_geojson_download_attachment(self):
        """GET /terrain/export-geojson?download=true must trigger file attachment download header."""
        response = client.get("/terrain/export-geojson?download=true")
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response.headers.get("content-disposition", ""))
        self.assertIn("bhoomi_teesta_terrain_intel.geojson", response.headers.get("content-disposition", ""))
        self.assertEqual(response.headers.get("content-type"), "application/geo+json")


if __name__ == "__main__":
    unittest.main()

