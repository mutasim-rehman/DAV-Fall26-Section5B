# CityLight Decision Log & Data Investigation Audit

## 1. Data Quality Audit & Cleaning Decisions (Traceable)

All cleaning rules are implemented deterministically in `citylight_pipeline.py` and logged to `output/audit_log.csv`.

| Dataset | Issue Detected | Records Affected | Action Taken & Justification |
| :--- | :--- | :---: | :--- |
| `feeder_register.csv` | Mixed capacity units (`MVA` vs `kVA`) | 6 | Converted `MVA` to `kVA` (×1000) and computed effective kW using data dictionary's `pf = 0.9`. |
| `energy_records.csv` | Exact duplicate `(feeder, month)` rows | 12 | Removed exact duplicates to prevent double-counting supply/billing. |
| `energy_records.csv` | Inconsistent feeder names (case, hyphens, `Fdr`, spaces) | 33 | Normalized via canonical name mapper to match `feeder_register.csv`. |
| `energy_records.csv` | Mid-year feeder renames (`Heritage`, `New Valley` from July) | 12 | Merged into `Court Road Feeder` and `Valley Feeder` per `field_notes.csv`. |
| `energy_records.csv` | Mixed energy (`MWh`) and load (`MW`) units | 35 energy, 18 load | Converted `MWh → kWh` (×1000) and `MW → kW` (×1000). |
| `energy_records.csv` | Negative `energy_supplied` (`Mango Grove`, `Well Side` 2025-03) | 2 | Sign-entry errors (`-207584`, `-268721` match adjacent months in magnitude); fixed with `abs()`. |
| `energy_records.csv` | Physically impossible `energy_billed > energy_supplied` | 5 | Verified `energy_supplied` followed smooth seasonal curve while `energy_billed` spiked; imputed `billed = supplied × clean_feeder_ratio` and flagged. |
| `energy_records.csv` | Missing values (`supplied`: 5, `billed`: 1, `peak_load`: 4) | 10 | Imputed using feeder's own clean billing ratio or median peak load; flagged for transparency. |
| `energy_records.csv` | **Emergency Memo:** Rural grid meters over-reported supply by 14% (Sep–Dec 2025) | 40 | Divided Rural Sep–Dec `energy_supplied` by `1.14` (`actual = recorded / 1.14`). Retained pre-memo baseline for exact before/after comparison. |
| `billing_records.csv` | Exact duplicates, messy feeder names, messy tariff labels (`Dom.`, `Ind.`) | 25 dups, 109 names, 23 tariffs | Deduplicated and standardized to 4 clean tariff categories (`Domestic`, `Commercial`, `Industrial`, `Agricultural`). |
| `billing_records.csv` | Missing `amount_paid_rs` | 18 | Imputed using that feeder-and-tariff's average collection rate; flagged. |
| `outage_logs.csv` | Exact duplicate `outage_id` rows | 60 | Removed exact duplicates. |
| `outage_logs.csv` | Mixed date formats (`DD/MM/YYYY` vs `YYYY-MM-DD`) | 364 timestamps | Parsed both formats explicitly and standardized to ISO `YYYY-MM-DD HH:MM`. |
| `outage_logs.csv` | Negative outage duration (`restoration_time < start_time`) | 25 | All 25 were same-day intervals of 0.5–3.5h matching normal outage durations; swapped reversed timestamps and flagged. |
| `outage_logs.csv` | Missing `restoration_time` | 20 | Imputed duration using cause-specific median outage duration and flagged. |

## 2. Suspicious Readings: Errors vs Genuine Operational Warnings

| Feeder / Period | Observation | Classification | Decision |
| :--- | :--- | :--- | :--- |
| **Lakeside Feeder (May–Dec 2025)** | 8 identical consecutive months (`276,157 kWh / 215,724 kWh / 764 kW`) | **Data Error (Manual Flatline)** | Confirmed by field note ("access problem, entered by hand"). Flagged `suspect_manual_flatline` and kept visible so managers know May–Dec energy data is stale. |
| **Dry Port Feeder (May 2025)** | Supply dipped ~35% while peak load stayed high (`1,525 kW`) | **Partial-Month Artifact** | Confirmed by field note ("Meter replaced. Supply recorded for only part of the month"). Flagged `partial_month_meter_replacement`; not deleted. |
| **Cement Feeder (Aug 2025)** | Energy dropped ~62% (`128,017 kWh`), loss stayed normal (`5.1%`) | **Genuine Event (NOT an error)** | Confirmed by field note ("Major consumer plant closed for annual maintenance"). Kept intact and flagged `genuine_plant_shutdown`. |
| **Old Bazaar & Maple Feeders** | Persistent 33–37% and 29–35% energy losses every month | **Genuine Warning (Theft/Bypass)** | Confirmed by field notes ("Illegal hook connections", "meters damaged/bypassed"). Kept intact as true operational risks. |
| **Canal & Rural Feeders (Sep–Dec 2025)** | Sudden ~10 pp jump in Rural losses starting September | **Systemic Metering Fault** | Field note flagged Canal Feeder; Board Memo confirmed 14% grid-meter over-reporting across all 10 Rural feeders. Corrected by `/ 1.14`. |

## 3. Analytical Questions Answered With Evidence

1. **Are troubled feeders in trouble for the same reason?** **No.** We identified three distinct failure archetypes:
   - *Multi-Crisis (Loss + Non-Payment + Overload):* `Pinewood` (28.9% loss, 69.0% coll, 39.7h ovl), `Mango Grove` (31.0% loss, 75.8% coll, 50.2h ovl), `Well Side` (28.1% loss, 74.7% coll, 36.1h ovl).
   - *Commercial / Financial Leakage Only:* `Meadow` (Rs 84.9M leakage, only 15.7h overload), `Old Bazaar` (35.2% loss, only 10.4h overload), `Museum` (Rs 62.5M leakage, 4.5h overload).
   - *Pure Transformer Overload Risk:* `Dry Port` (114.7% peak loading, 55.6h overload, yet low 12.9% loss and 88.8% collection!) and `Brick Kiln` (65.5h overload, 106.7% load).
2. **Do regional averages hide feeder differences?** **Yes — massively.**
   - *Rural* averages 24.0% loss (post-fix), yet spans `Pasture` (**8.9%**) to `Mango Grove` (**31.0%**).
   - *Central* averages 18.2% loss, yet spans `City Park` (**12.4%**) to `Old Bazaar` (**35.2%**).
   - *Industrial* averages 15.4h overload, yet spans **0.0h** to `Dry Port` (**55.6h**).
3. **Statistical Relationships (n = 40 feeders, Post-Memo):**
   - **Peak Loading % vs Overload Outage Hours:** `r = 0.8634, p < 0.0001` — strong, statistically significant positive association consistent with thermal transformer stress.
   - **Peak Loading % vs Total Outage Hours:** `r = 0.6701, p = 0.000002` — moderate-strong positive association (storms/line faults/maintenance account for the rest).
   - **Energy Loss % vs Unpaid Bill %:** `r = 0.8822, p < 0.0001` — strong statistical co-occurrence, **NOT** proof that theft causes non-payment (or vice versa); both cluster in feeders with weak commercial enforcement and aging assets, with clear exceptions (`Library`, `Dry Port`).

## 4. Feature Engineering & Priority Score Formula

We engineered **8 core features**: `loss_pct`, `unbilled_value_rs`, `collection_rate_pct`, `financial_leakage_rs`, `overload_outage_hours`, `peak_loading_pct`, `loss_trend_pp` (H2 minus H1 loss %), and `consumer_outage_hours`, combined into a normalized **0–100 Priority Score**:
- `30%` Financial Leakage (Rs) + `20%` Energy Loss % + `15%` Unpaid Bill % + `20%` Overload Outage Hours + `15%` Peak Loading %.
