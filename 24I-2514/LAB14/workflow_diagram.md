# CityLight Analytics Workflow Diagram, Success Measures & Tool Choices

## 1. End-to-End Analytics Workflow

```mermaid
flowchart TD
    A["Raw Data Sources (5 CSVs)<br/>feeder_register, energy_records,<br/>billing_records, outage_logs, field_notes"] --> B["Stage 1A: Audit & Cleaning<br/>(citylight_pipeline.py - Basic Python)"]
    B --> B1["Normalize names & mid-year renames<br/>(Heritage -> Court Road, New Valley -> Valley)"]
    B --> B2["Convert mixed units<br/>(MVA->kVA, MWh->kWh, MW->kW)"]
    B --> B3["Deduplicate & fix invalid values<br/>(negatives, billed>supplied, swapped outage times)"]
    B --> B4["Apply Emergency Memo Correction<br/>(Rural Sep-Dec supplied / 1.14)"]
    B --> B5["Flag genuine events & warnings<br/>(Cement shutdown, Dry Port meter, Lakeside flatline)"]

    B1 & B2 & B3 & B4 & B5 --> C["Stage 1B: Feature Engineering & Statistics<br/>(8+ features, Pearson r & p-values, Regional Spreads)"]
    C --> D["Stage 1C: Portfolio Optimization & Scenarios<br/>(Pre-Memo Rs 100M vs Post-Memo Rs 70M + 4-Region Rule)"]
    D --> E["Trusted Single-Source Exports (output/)<br/>clean CSVs + audit_log.csv + analysis_results.json + dashboard_data.js"]

    E --> F["Stage 2: Boardroom Decision System<br/>(boardroom_dashboard.html)<br/>3-Level Drill-Down & Live Effectiveness Sliders"]
    E --> G["Stage 3: Public Citizen Visual<br/>(public_visual.html)<br/>40-Feeder Animated SVG + Linked Monthly History"]
    E --> H["Board Deliverables<br/>(board_recommendation.md & decision_log.md)"]
```

## 2. Measurable Definition of "Best" (Success Measures)

Because the Finance Director, Chief Engineer, Consumer Representative, and Energy Regulator have conflicting goals, we define **"best"** as a **balanced, transparent multi-objective target**:
1. **Financial Viability (Finance / Banks):** Achieve a payback period under **1.5 years even in the Low (pessimistic) effectiveness scenario**, recovering at least **Rs 45M–85M/year** in cash to restore bank credit.
2. **Grid Reliability (Chief Engineer / Regulator):** Cut at least **50+ hours/year of overload outages** by upgrading transformers exceeding **100% peak loading**, preventing summer network collapse.
3. **Regional Fairness (Regulator / Consumer Representative):** Fund **at least one feeder in all four regions** (Central, Industrial, Suburban, Rural) and base every selection on verified, bias-corrected feeder data rather than regional stereotypes.
4. **Budget Discipline:** Strictly stay within the revised **Rs 70 million** cap (Rs 69.0M spent, Rs 1.0M contingency).

## 3. Tool Choices & Justifications

| Stage | Tool Chosen | Justification |
| :--- | :--- | :--- |
| **Stage 1: Cleaning, Features, Stats & Modeling** | **Basic Python 3 (Standard Library only: `csv`, `json`, `math`, `statistics`, `datetime`, `re`)** | 100% re-runnable, zero external package installation issues, fully auditable line-by-line during viva, and generates a single source of truth so all outputs agree exactly. |
| **Stage 2: Boardroom Decision System** | **Interactive HTML/CSS/JS BI App (`boardroom_dashboard.html`)** | Loads `output/dashboard_data.js` directly; opens offline in any browser with zero licensing barriers; supports instant 3-level drill-down (Company → Region → Feeder) and live effectiveness sliders. |
| **Stage 3: Public Citizen Visual** | **Code-Driven Interactive SVG (`public_visual.html`)** | Uses explicit JavaScript `enter / update / exit` DOM lifecycle control (`bubbleRegistry` Map) with smooth CSS/SVG transitions between Current and Expected states and linked monthly history. |
| **Documentation & Reporting** | **Markdown + Mermaid Diagrams** | Version-controllable, clean, concise, and easy to export to PDF or Word for board submission. |
