# VARSHA — Teesta Corridor Flood-Response Demonstration Scenario

> **DEMONSTRATION MODE — HARDCODED DATA — NOT LIVE OPERATIONAL INTELLIGENCE**  
> All figures, coordinates, hydrographs, and satellite scenes in this scenario are hardcoded demonstration datasets inside `src/data/` for frontend presentation purposes only.

---

## 1. Initial Emergency Situation

- **Corridor:** Teesta River Corridor (`teesta_full`, spanning North Sikkim alpine gorges to Jalpaiguri plains in North Bengal).
- **Simulated Event Context:** A severe monsoon/glacial-surge event produces a `+6m` baseline surge across the Teesta valley (with scenario exploration up to `+18m` and `+30m`), triggering widespread bankfull overtopping, gorge-wall landslides, and power/road disruptions across **11 monitored settlements**.
- **Headline Demo Metrics (Full Basin):**
  - **11** Monitored Settlements (`7` High/Critical risk; `4` Critical: **Teesta Bazar**, **Singtam**, **Rangpo**, **Chungthang**).
  - **6** Isolated Settlements (`Singtam`, `Rangpo`, `Teesta Bazar`, `Sevoke Gorge`, `Mangan`, `Chungthang`).
  - **2 of 5** Primary Road Corridors `SEVERED` (`NH-10 Sevoke–Teesta Bazar–Rangpo–Singtam` and `North Sikkim Highway Gangtok–Mangan–Chungthang`).
  - **125.3 km²** simulated anomalous flood extent across **5** mapped flood zones.

---

## 2. Affected Settlements (Consistent Hardcoded Dataset)

| Settlement | AOI | Elev / Slope | Thalweg Margin | Flood Depth / % | Isolation | Priority Tier |
|---|---|---|---|---|---|---|
| **Teesta Bazar** | `teesta_middle` | `205m` / `24.8°` | `+6.0m` | `5.6m` (`79%`) | `ISOLATED` | `CRITICAL` |
| **Singtam** | `teesta_middle` | `358m` / `18.4°` | `+6.0m` | `4.8m` (`68%`) | `ISOLATED` | `CRITICAL` |
| **Chungthang** | `teesta_upper` | `1790m` / `29.1°` | `+15.0m` | `4.5m` (`58%`) | `ISOLATED` | `CRITICAL` |
| **Rangpo** | `teesta_middle` | `318m` / `16.2°` | `+6.0m` | `4.2m` (`61%`) | `ISOLATED` | `CRITICAL` |
| **Jalpaiguri Plains** | `teesta_lower` | `84m` / `1.4°` | `+3.0m` | `2.9m` (`52%`) | `RESTRICTED` | `HIGH` |
| **Sevoke Gorge** | `teesta_middle` | `178m` / `27.5°` | `+8.0m` | `3.4m` (`44%`) | `ISOLATED` | `HIGH` |
| **Mangan** | `teesta_upper` | `956m` / `26.4°` | `+116.0m` | `0.8m` (`14%`) | `ISOLATED` | `HIGH` |
| **Bagrakote** | `teesta_lower` | `218m` / `3.8°` | `+8.0m` | `1.9m` (`32%`) | `RESTRICTED` | `MODERATE` |
| **Kalimpong Ridge** | `teesta_middle` | `1248m` / `11.4°` | `+1033.0m` | `0.0m` (`0%`) | `RESTRICTED` | `LOW` |
| **Gangtok** | `teesta_middle` | `1648m` / `13.8°` | `+1158.0m` | `0.0m` (`0%`) | `RESTRICTED` | `LOW` |
| **Siliguri** | `teesta_lower` | `121m` / `1.9°` | `+7.0m` | `0.3m` (`7%`) | `ACCESSIBLE` | `LOW` |

---

## 3. End-to-End Storyline Progression

1. **Terrain Vulnerability (BHOOMI):** Across the `28,627.61 km²` corridor (`31m` to `8,252m` elevation), **Zone 1 (Lower Teesta Floodplains)** submerges earliest due to `<1.5°` flat slopes and `+0.8m–+3.0m` thalweg margins, while **Zone 3 (Singtam/Rangpo/Teesta Bazar)** suffers rapid gorge surge and `≥25°` slope cutoffs. **Kalimpong Ridge** (`+1,033m`) and **Gangtok** (`+1,158m`) remain `TERRAIN_SAFE` refuge hubs.
2. **Flood Progression (Flood Analysis):** Simulated Sentinel-1 C-SAR comparison (`2023-09-28` vs. `2023-10-05`, `-16.0 dB` backscatter / `-3.0 dB` change) isolates `125.3 km²` of anomalous floodwater while excluding `342.6 km²` of steep mountain radar shadow and `18.4 km²` of permanent riverbed.
3. **Settlement Isolation & Priority Triage:** NH-10 (`64.2 km`, 7 washouts) and the North Sikkim Highway (`78.5 km`, 5 landslide/bridge cutoffs) are `SEVERED`, leaving `6` settlements `ISOLATED`. Under default `35/30/20/15` weights, **Teesta Bazar**, **Singtam**, **Chungthang**, and **Rangpo** rank `CRITICAL`.
4. **Rescue Routing & HLZ Selection:** Because surface corridors into the middle and upper gorges are severed, VARSHA recommends simulated rotorcraft air-bridges from **Gangtok Libing Army Helipad** (`95/100` suitability) and **Kalimpong Delo Ridge Helipad** (`94/100`), while **Jalpaiguri Plains** uses a simulated `44.8 km` rail-to-truck shuttle from **Siliguri / NJP Railhead**.
5. **GloFAS River Intelligence:** The **Teesta Bazar Virtual Gauge** shows current simulated discharge at `2,140 m³/s` rising to a `D+3` peak of `3,420 m³/s` (exceeding the `2,800 m³/s` 5-year threshold), while **Jalpaiguri Domohani** peaks at `4,860 m³/s` on `D+3`.
6. **Night-Light Outage Assessment:** Simulated VIIRS VNP46A2 DNB comparisons show `84%` radiance drop in **Teesta Bazar**, `81%` in **Chungthang**, and `78%` in **Singtam**, with `Mangan` and `Chungthang` flagged `PARTIAL_CLOUD` (`28%` cloud cover) so operators do not misinterpret cloud obstruction as a confirmed blackout.
7. **Historical Satellite & Ground Recon:** A 4-grid temporal comparison (`2022` baseline, `2023` SAR surge, `2024` NDWI scour, `2025` VIIRS) and 6 bundled SVG reconnaissance schematics contextualize bridge severance, debris chutes, and HLZ platforms.
8. **Final SITREP Generation:** The operator reviews editable recommendations in the **SITREP Report Center** and downloads `VARSHA_SITREP_TEESTA_FULL_DEMO.pdf` directly from the browser.
