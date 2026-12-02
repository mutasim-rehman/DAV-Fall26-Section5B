"""
CityLight Electricity Company - Open Ended Lab Analytics Pipeline
Uses ONLY basic Python standard library (csv, json, math, statistics, datetime, re, collections, os).
Re-runnable end-to-end script:
  1. Audits & cleans all 5 raw CSV files with traceable audit log.
  2. Engineers 8+ meaningful feeder-level & monthly features.
  3. Runs statistical checks & hypothesis tests (correlations, p-values, regional traps).
  4. Evaluates Pre-Memo (Rs 100M) and Post-Memo Revised (Rs 70M + regional equity + Rural 14% meter fix) investment plans.
  5. Exports trusted CSVs, JSON, and dashboard_data.js for Stage 2 & Stage 3 visuals.
"""

import csv
import json
import math
import os
import re
import statistics
from collections import defaultdict
from datetime import datetime, timedelta

DATA_DIR = "data"
OUT_DIR = "output"
os.makedirs(OUT_DIR, exist_ok=True)

POWER_FACTOR = 0.9  # From data_dictionary.txt: peak kW / (capacity kVA * 0.9)

OPTIONS = {
    "anti_theft": {
        "name": "Anti-theft cabling",
        "cost_m": 12.0,
        "low": 0.30,
        "mid": 0.40,
        "high": 0.50,
        "target": "unbilled",
    },
    "transformer": {
        "name": "Transformer upgrade",
        "cost_m": 15.0,
        "low": 0.45,
        "mid": 0.575,
        "high": 0.70,
        "target": "overload_hours",
    },
    "smart_meter": {
        "name": "Smart metering",
        "cost_m": 8.0,
        "low": 0.35,
        "mid": 0.475,
        "high": 0.60,
        "target": "unpaid",
    },
    "community": {
        "name": "Community recovery programme",
        "cost_m": 3.0,
        "low": 0.10,
        "mid": 0.175,
        "high": 0.25,
        "target": "unpaid",
    },
}

# Pre-Memo Plans (Budget: Rs 100M)
PRE_MEMO_PLAN_A = {
    "id": "pre_balanced",
    "name": "Pre-Memo Plan A: Balanced Recovery & Reliability (Recommended Pre-Memo)",
    "budget_limit_m": 100.0,
    "allocations": [
        {"feeder_name": "Meadow Feeder", "options": ["anti_theft", "smart_meter"], "reason": "Highest total financial leakage (Rs 84.9M/yr); fast 0.55-yr payback."},
        {"feeder_name": "Pinewood Feeder", "options": ["anti_theft", "smart_meter"], "reason": "#1 overall priority score (74.0); worst collection rate (69.0%) and 28.9% loss."},
        {"feeder_name": "Well Side Feeder", "options": ["anti_theft", "smart_meter"], "reason": "#3 pre-memo priority (70.4); high apparent Rural loss (31.1%) and low collection (74.7%)."},
        {"feeder_name": "Dry Port Feeder", "options": ["transformer"], "reason": "Highest peak loading in company (114.7%) & 55.6h overload; protects industrial revenue."},
        {"feeder_name": "Brick Kiln Feeder", "options": ["transformer"], "reason": "Highest overload outage hours in company (65.5h) & 106.7% peak loading."},
        {"feeder_name": "Library Feeder", "options": ["smart_meter"], "reason": "Rs 32.1M unpaid bills in Central region; rapid 0.52-yr payback."},
    ],
}

PRE_MEMO_PLAN_B = {
    "id": "pre_finance",
    "name": "Pre-Memo Plan B: Finance-First Pure Cash Recovery (Rejected Alternative)",
    "budget_limit_m": 100.0,
    "allocations": [
        {"feeder_name": "Meadow Feeder", "options": ["anti_theft", "smart_meter"], "reason": "Maximize cash recovery."},
        {"feeder_name": "Library Feeder", "options": ["anti_theft", "smart_meter"], "reason": "Maximize cash recovery."},
        {"feeder_name": "Museum Feeder", "options": ["anti_theft", "smart_meter"], "reason": "Maximize cash recovery."},
        {"feeder_name": "Pinewood Feeder", "options": ["anti_theft", "smart_meter"], "reason": "Maximize cash recovery."},
        {"feeder_name": "Well Side Feeder", "options": ["anti_theft", "smart_meter"], "reason": "Maximize cash recovery."},
    ],
}

# Post-Memo Revised Plans (Budget: Rs 70M, >= 1 feeder in every region, after Rural 14% meter fix)
POST_MEMO_PLAN_A = {
    "id": "post_balanced",
    "name": "Revised Plan A: Balanced & Regulator-Compliant (FINAL RECOMMENDED)",
    "budget_limit_m": 70.0,
    "allocations": [
        {"feeder_name": "Meadow Feeder", "options": ["anti_theft", "smart_meter"], "reason": "#1 cash leakage (Rs 84.9M/yr); anchors bankable cash recovery (~Rs 36.4M/yr mid)."},
        {"feeder_name": "Pinewood Feeder", "options": ["smart_meter"], "reason": "#1 priority score (74.0) & worst collection (69.0%); scaled back to Smart Metering due to Rs 30M cut."},
        {"feeder_name": "Library Feeder", "options": ["smart_meter"], "reason": "Central region anchor; Rs 32.1M unpaid delivers fastest payback (0.52 yr)."},
        {"feeder_name": "Dry Port Feeder", "options": ["transformer"], "reason": "Industrial region anchor; 114.7% peak load & 55.6h overload prevents summer collapse."},
        {"feeder_name": "Brick Kiln Feeder", "options": ["transformer"], "reason": "Rural reliability anchor; company-worst 65.5h overload hours cut by ~37.7h."},
        {"feeder_name": "Mango Grove Feeder", "options": ["community"], "reason": "NEW ENTRY: #2 priority score (68.4); low-cost Rs 3M community support recovers ~Rs 2.6M/yr."},
    ],
}

POST_MEMO_PLAN_B = {
    "id": "post_finance",
    "name": "Revised Plan B: Finance-First Regulator-Compliant (Rejected Alternative)",
    "budget_limit_m": 70.0,
    "allocations": [
        {"feeder_name": "Meadow Feeder", "options": ["anti_theft", "smart_meter"], "reason": "Maximize cash recovery (Suburban)."},
        {"feeder_name": "Library Feeder", "options": ["smart_meter"], "reason": "Maximize cash recovery (Central)."},
        {"feeder_name": "Museum Feeder", "options": ["smart_meter"], "reason": "Maximize cash recovery (Central)."},
        {"feeder_name": "Pinewood Feeder", "options": ["smart_meter"], "reason": "Maximize cash recovery (Suburban)."},
        {"feeder_name": "Dry Port Feeder", "options": ["smart_meter"], "reason": "Satisfies Industrial via cash-only option; leaves 114.7% transformer unfixed."},
        {"feeder_name": "Well Side Feeder", "options": ["anti_theft", "community"], "reason": "Satisfies Rural via cash-only options; leaves 65.5h overload unfixed."},
        {"feeder_name": "Old Bazaar Feeder", "options": ["community"], "reason": "Uses final Rs 3M for Central unpaid bills."},
    ],
}


def load_csv(filename):
    path = os.path.join(DATA_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(filename, rows, fieldnames):
    path = os.path.join(OUT_DIR, filename)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def student_t_two_tailed_p(t_abs, df):
    """Two-tailed p-value for Student's t using basic Simpson integration of the t PDF."""
    coeff = math.gamma((df + 1) / 2.0) / (math.sqrt(df * math.pi) * math.gamma(df / 2.0))

    def pdf(x):
        return coeff * ((1.0 + (x * x) / df) ** (-(df + 1) / 2.0))

    steps = 1000
    h = t_abs / steps
    s = pdf(0.0) + pdf(t_abs)
    for i in range(1, steps):
        x = i * h
        s += (4.0 if i % 2 == 1 else 2.0) * pdf(x)
    cdf_half = s * h / 3.0
    return max(0.0, min(1.0, 1.0 - 2.0 * cdf_half))


def pearson_r_and_p(xs, ys):
    """Compute Pearson r and two-tailed p-value using basic Python."""
    n = len(xs)
    if n < 3:
        return 0.0, 1.0
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den_x = math.sqrt(sum((x - mx) ** 2 for x in xs))
    den_y = math.sqrt(sum((y - my) ** 2 for y in ys))
    if den_x == 0 or den_y == 0:
        return 0.0, 1.0
    r = max(-1.0, min(1.0, num / (den_x * den_y)))
    if abs(r) >= 0.999999:
        return round(r, 4), 0.0
    df = n - 2
    t_stat = abs(r) * math.sqrt(df / (1.0 - r * r))
    p_val = student_t_two_tailed_p(t_stat, df)
    return round(r, 4), round(p_val, 6)


def build_name_mapper(reg_rows):
    """Map messy feeder names & mid-year renames to canonical feeder_register names."""
    base_map = {}
    for r in reg_rows:
        base = r["feeder_name"].lower().replace(" feeder", "").strip()
        base_map[base] = r["feeder_name"]
    # From field_notes.csv: renamed from July 2025
    base_map["heritage"] = "Court Road Feeder"
    base_map["new valley"] = "Valley Feeder"

    def canonicalize(raw_name):
        s = raw_name.strip().lower().replace("-", " ")
        s = re.sub(r"\s+", " ", s)
        s = re.sub(r"\s*(feeder|fdr)$", "", s).strip()
        if s not in base_map:
            raise ValueError(f"Unknown feeder name: {raw_name}")
        return base_map[s]

    return canonicalize


def clean_all_data(apply_rural_memo_fix=False):
    """Run full cleaning & auditing pipeline. Returns cleaned tables + audit log."""
    audit = []

    # 1. FEEDER REGISTER
    reg_raw = load_csv("feeder_register.csv")
    canon = build_name_mapper(reg_raw)
    feeders = {}
    mva_count = 0
    for r in reg_raw:
        cap_parts = r["transformer_capacity"].strip().split()
        cap_val = float(cap_parts[0])
        cap_unit = cap_parts[1]
        if cap_unit == "MVA":
            cap_kva = cap_val * 1000.0
            mva_count += 1
        else:
            cap_kva = cap_val
        feeders[r["feeder_name"]] = {
            "feeder_id": r["feeder_id"],
            "feeder_name": r["feeder_name"],
            "region": r["region"],
            "consumer_types": r["consumer_types"],
            "consumer_count": int(r["consumer_count"]),
            "capacity_kva": round(cap_kva, 2),
            "capacity_kw": round(cap_kva * POWER_FACTOR, 2),
        }
    audit.append({
        "dataset": "feeder_register.csv",
        "issue": "Mixed transformer capacity units (MVA vs kVA)",
        "action": "Converted MVA to kVA (x1000) and computed effective kW at 0.9 power factor",
        "records_affected": mva_count,
    })

    # 2. ENERGY RECORDS
    energy_raw = load_csv("energy_records.csv")
    e_name_fixed = 0
    e_rename_fixed = 0
    e_dups_removed = 0
    e_mwh_converted = 0
    e_mw_converted = 0
    e_neg_fixed = 0
    e_billed_gt_sup = 0
    e_missing_sup = 0
    e_missing_bil = 0
    e_missing_peak = 0
    e_rural_fix_count = 0

    dedup_energy = {}
    for r in energy_raw:
        raw_fn = r["feeder_name"]
        cn = canon(raw_fn)
        if raw_fn != cn:
            if "heritage" in raw_fn.lower() or "new valley" in raw_fn.lower():
                e_rename_fixed += 1
            else:
                e_name_fixed += 1

        key = (cn, r["month"].strip())
        if key in dedup_energy:
            e_dups_removed += 1
            continue

        eu = r["energy_unit"].strip()
        lu = r["load_unit"].strip()
        e_mult = 1000.0 if eu == "MWh" else 1.0
        l_mult = 1000.0 if lu == "MW" else 1.0
        if eu == "MWh":
            e_mwh_converted += 1
        if lu == "MW":
            e_mw_converted += 1

        es = float(r["energy_supplied"]) * e_mult if r["energy_supplied"].strip() != "" else None
        eb = float(r["energy_billed"]) * e_mult if r["energy_billed"].strip() != "" else None
        pl = float(r["peak_load"]) * l_mult if r["peak_load"].strip() != "" else None

        flags = []
        if es is not None and es < 0:
            es = abs(es)
            e_neg_fixed += 1
            flags.append("negative_supplied_sign_fixed")

        if apply_rural_memo_fix and feeders[cn]["region"] == "Rural" and r["month"].strip() in ("2025-09", "2025-10", "2025-11", "2025-12"):
            if es is not None:
                es = es / 1.14
                e_rural_fix_count += 1
                flags.append("rural_meter_14pct_corrected")

        dedup_energy[key] = {
            "feeder_name": cn,
            "month": r["month"].strip(),
            "energy_supplied_kwh": es,
            "energy_billed_kwh": eb,
            "peak_load_kw": pl,
            "flags": flags,
        }

    feeder_ratios = defaultdict(list)
    feeder_peaks = defaultdict(list)
    for row in dedup_energy.values():
        es = row["energy_supplied_kwh"]
        eb = row["energy_billed_kwh"]
        pl = row["peak_load_kw"]
        if es is not None and eb is not None and es > 0 and eb <= es:
            feeder_ratios[row["feeder_name"]].append(eb / es)
        if pl is not None and pl > 0:
            feeder_peaks[row["feeder_name"]].append(pl)

    avg_ratio = {fn: statistics.mean(vals) for fn, vals in feeder_ratios.items()}
    med_peak = {fn: statistics.median(vals) for fn, vals in feeder_peaks.items()}

    for key, row in dedup_energy.items():
        fn, m = key
        es = row["energy_supplied_kwh"]
        eb = row["energy_billed_kwh"]
        pl = row["peak_load_kw"]
        ratio = avg_ratio[fn]

        if es is not None and eb is not None and eb > es:
            row["energy_billed_kwh"] = round(es * ratio, 1)
            e_billed_gt_sup += 1
            row["flags"].append("billed_gt_supplied_imputed")

        if es is None and eb is not None:
            row["energy_supplied_kwh"] = round(eb / ratio, 1)
            e_missing_sup += 1
            row["flags"].append("missing_supplied_imputed")

        if eb is None and es is not None:
            row["energy_billed_kwh"] = round(es * ratio, 1)
            e_missing_bil += 1
            row["flags"].append("missing_billed_imputed")

        if pl is None:
            row["peak_load_kw"] = round(med_peak[fn], 1)
            e_missing_peak += 1
            row["flags"].append("missing_peak_imputed")

        if fn == "Lakeside Feeder" and m >= "2025-05":
            row["flags"].append("suspect_manual_flatline")
        if fn == "Dry Port Feeder" and m == "2025-05":
            row["flags"].append("partial_month_meter_replacement")
        if fn == "Cement Feeder" and m == "2025-08":
            row["flags"].append("genuine_plant_shutdown")
        if fn == "Old Bazaar Feeder":
            row["flags"].append("confirmed_illegal_hooks_warning")
        if fn == "Maple Feeder":
            row["flags"].append("confirmed_bypassed_meters_warning")

        row["energy_supplied_kwh"] = round(row["energy_supplied_kwh"], 1)
        row["energy_billed_kwh"] = round(row["energy_billed_kwh"], 1)
        row["peak_load_kw"] = round(row["peak_load_kw"], 1)

    audit.extend([
        {"dataset": "energy_records.csv", "issue": "Exact duplicate (feeder, month) rows", "action": "Removed duplicate rows", "records_affected": e_dups_removed},
        {"dataset": "energy_records.csv", "issue": "Inconsistent feeder name casing/spacing/suffix", "action": "Standardized to canonical feeder_register names", "records_affected": e_name_fixed},
        {"dataset": "energy_records.csv", "issue": "Mid-year feeder renames (Heritage / New Valley)", "action": "Merged with Court Road Feeder / Valley Feeder per field_notes", "records_affected": e_rename_fixed},
        {"dataset": "energy_records.csv", "issue": "Mixed energy units (MWh vs kWh)", "action": "Converted MWh to kWh (x1000)", "records_affected": e_mwh_converted},
        {"dataset": "energy_records.csv", "issue": "Mixed peak load units (MW vs kW)", "action": "Converted MW to kW (x1000)", "records_affected": e_mw_converted},
        {"dataset": "energy_records.csv", "issue": "Negative energy_supplied sign-entry errors", "action": "Took absolute value (Mango Grove & Well Side 2025-03)", "records_affected": e_neg_fixed},
        {"dataset": "energy_records.csv", "issue": "Impossible energy_billed > energy_supplied", "action": "Flagged and imputed billed using feeder clean billing ratio", "records_affected": e_billed_gt_sup},
        {"dataset": "energy_records.csv", "issue": "Missing energy_supplied values", "action": "Imputed from energy_billed / feeder clean billing ratio", "records_affected": e_missing_sup},
        {"dataset": "energy_records.csv", "issue": "Missing energy_billed values", "action": "Imputed from energy_supplied * feeder clean billing ratio", "records_affected": e_missing_bil},
        {"dataset": "energy_records.csv", "issue": "Missing peak_load values", "action": "Imputed using feeder median peak load", "records_affected": e_missing_peak},
        {"dataset": "energy_records.csv", "issue": "Lakeside Feeder identical flatlined readings (May-Dec)", "action": "Kept & flagged suspect_manual_flatline per field note", "records_affected": 8},
        {"dataset": "energy_records.csv", "issue": "Dry Port Feeder May partial month & Cement Aug shutdown", "action": "Kept & flagged (genuine operational events, not deleted)", "records_affected": 2},
    ])
    if apply_rural_memo_fix:
        audit.append({
            "dataset": "energy_records.csv",
            "issue": "Memo: Rural grid meters over-reported supply by 14% (Sep-Dec 2025)",
            "action": "Divided Rural Sep-Dec energy_supplied by 1.14",
            "records_affected": e_rural_fix_count,
        })

    # 3. BILLING RECORDS
    billing_raw = load_csv("billing_records.csv")
    b_dups = 0
    b_name_fixed = 0
    b_tariff_fixed = 0
    b_missing_paid = 0

    tariff_map = {
        "domestic": "Domestic",
        "dom.": "Domestic",
        "commercial": "Commercial",
        "industrial": "Industrial",
        "ind.": "Industrial",
        "agricultural": "Agricultural",
    }

    dedup_billing = {}
    for r in billing_raw:
        raw_fn = r["feeder_name"]
        cn = canon(raw_fn)
        if raw_fn != cn:
            b_name_fixed += 1
        raw_tc = r["tariff_category"]
        tc = tariff_map[raw_tc.strip().lower()]
        if raw_tc != tc:
            b_tariff_fixed += 1
        m = r["month"].strip()
        key = (cn, m, tc)
        if key in dedup_billing:
            b_dups += 1
            continue
        ab = float(r["amount_billed_rs"])
        ap = float(r["amount_paid_rs"]) if r["amount_paid_rs"].strip() != "" else None
        dedup_billing[key] = {
            "feeder_name": cn,
            "month": m,
            "tariff_category": tc,
            "amount_billed_rs": ab,
            "amount_paid_rs": ap,
            "imputed": False,
        }

    ft_ratios = defaultdict(list)
    for row in dedup_billing.values():
        if row["amount_paid_rs"] is not None and row["amount_billed_rs"] > 0:
            ft_ratios[(row["feeder_name"], row["tariff_category"])].append(row["amount_paid_rs"] / row["amount_billed_rs"])
    ft_avg = {k: statistics.mean(v) for k, v in ft_ratios.items()}

    for row in dedup_billing.values():
        if row["amount_paid_rs"] is None:
            ratio = ft_avg[(row["feeder_name"], row["tariff_category"])]
            row["amount_paid_rs"] = round(row["amount_billed_rs"] * ratio, 0)
            row["imputed"] = True
            b_missing_paid += 1

    audit.extend([
        {"dataset": "billing_records.csv", "issue": "Exact duplicate (feeder, month, tariff) rows", "action": "Removed duplicate rows", "records_affected": b_dups},
        {"dataset": "billing_records.csv", "issue": "Inconsistent feeder names & renames", "action": "Standardized to canonical names", "records_affected": b_name_fixed},
        {"dataset": "billing_records.csv", "issue": "Inconsistent tariff category labels (Dom., Ind., case)", "action": "Standardized to Domestic/Commercial/Industrial/Agricultural", "records_affected": b_tariff_fixed},
        {"dataset": "billing_records.csv", "issue": "Missing amount_paid_rs values", "action": "Imputed using feeder-tariff average collection rate", "records_affected": b_missing_paid},
    ])

    # 4. OUTAGE LOGS
    outages_raw = load_csv("outage_logs.csv")
    o_dups = 0
    o_name_fixed = 0
    o_cause_fixed = 0
    o_date_reformatted = 0
    o_swapped = 0
    o_missing_rest = 0

    cause_map = {
        "overload": "Overload",
        "transformer fault": "Transformer fault",
        "line fault": "Line fault",
        "planned maintenance": "Planned maintenance",
        "storm": "Storm",
        "cable damage": "Cable damage",
    }

    def parse_dt(s):
        s = s.strip()
        for fmt in ("%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M"):
            try:
                return datetime.strptime(s, fmt), fmt
            except ValueError:
                pass
        raise ValueError(f"Unparseable datetime: {s}")

    dedup_outages = {}
    for r in outages_raw:
        oid = r["outage_id"].strip()
        if oid in dedup_outages:
            o_dups += 1
            continue
        raw_fn = r["feeder_name"]
        cn = canon(raw_fn)
        if raw_fn != cn:
            o_name_fixed += 1
        raw_c = r["reported_cause"]
        cause = cause_map[raw_c.strip().lower()]
        if raw_c != cause:
            o_cause_fixed += 1

        st, sf = parse_dt(r["start_time"])
        if sf != "%Y-%m-%d %H:%M":
            o_date_reformatted += 1
        rt_str = r["restoration_time"].strip()
        flag = ""
        if rt_str == "":
            rt = None
            dur_h = None
            flag = "missing_restoration_imputed"
        else:
            rt, rf = parse_dt(rt_str)
            if rf != "%Y-%m-%d %H:%M":
                o_date_reformatted += 1
            if rt < st:
                st, rt = rt, st
                o_swapped += 1
                flag = "swapped_start_restoration_fixed"
            dur_h = round((rt - st).total_seconds() / 3600.0, 3)

        dedup_outages[oid] = {
            "outage_id": oid,
            "feeder_name": cn,
            "month": st.strftime("%Y-%m"),
            "start_time": st,
            "restoration_time": rt,
            "duration_hours": dur_h,
            "reported_cause": cause,
            "flag": flag,
        }

    cause_durs = defaultdict(list)
    for row in dedup_outages.values():
        if row["duration_hours"] is not None:
            cause_durs[row["reported_cause"]].append(row["duration_hours"])
    cause_med = {c: round(statistics.median(v), 3) for c, v in cause_durs.items()}

    for row in dedup_outages.values():
        if row["duration_hours"] is None:
            med_h = cause_med[row["reported_cause"]]
            row["duration_hours"] = med_h
            row["restoration_time"] = row["start_time"] + timedelta(hours=med_h)
            o_missing_rest += 1

    audit.extend([
        {"dataset": "outage_logs.csv", "issue": "Exact duplicate outage_id rows", "action": "Removed duplicate outage logs", "records_affected": o_dups},
        {"dataset": "outage_logs.csv", "issue": "Inconsistent feeder names & renames", "action": "Standardized to canonical names", "records_affected": o_name_fixed},
        {"dataset": "outage_logs.csv", "issue": "Inconsistent reported_cause casing/trailing spaces", "action": "Standardized to 6 clean cause categories", "records_affected": o_cause_fixed},
        {"dataset": "outage_logs.csv", "issue": "Mixed datetime formats (DD/MM/YYYY vs YYYY-MM-DD)", "action": "Standardized all timestamps to ISO YYYY-MM-DD HH:MM", "records_affected": o_date_reformatted},
        {"dataset": "outage_logs.csv", "issue": "Negative outage duration (restoration < start)", "action": "Swapped reversed start/restoration timestamps (same-day 0.5-3.5h)", "records_affected": o_swapped},
        {"dataset": "outage_logs.csv", "issue": "Missing restoration_time values", "action": "Imputed duration using cause-specific median outage duration", "records_affected": o_missing_rest},
    ])

    return feeders, dedup_energy, dedup_billing, dedup_outages, audit


def engineer_features(feeders, energy, billing, outages):
    """Build monthly panel (480 rows) and feeder summary (40 rows) with 8+ engineered features."""
    bill_fm = defaultdict(lambda: {"billed": 0.0, "paid": 0.0})
    bill_f_tariff = defaultdict(lambda: defaultdict(lambda: {"billed": 0.0, "paid": 0.0}))
    for r in billing.values():
        bill_fm[(r["feeder_name"], r["month"])]["billed"] += r["amount_billed_rs"]
        bill_fm[(r["feeder_name"], r["month"])]["paid"] += r["amount_paid_rs"]
        bill_f_tariff[r["feeder_name"]][r["tariff_category"]]["billed"] += r["amount_billed_rs"]
        bill_f_tariff[r["feeder_name"]][r["tariff_category"]]["paid"] += r["amount_paid_rs"]

    out_fm = defaultdict(lambda: {"count": 0, "hours": 0.0, "overload_hours": 0.0, "overload_count": 0})
    out_f_cause = defaultdict(lambda: defaultdict(float))
    for r in outages.values():
        k = (r["feeder_name"], r["month"])
        out_fm[k]["count"] += 1
        out_fm[k]["hours"] += r["duration_hours"]
        out_f_cause[r["feeder_name"]][r["reported_cause"]] += r["duration_hours"]
        if r["reported_cause"] == "Overload":
            out_fm[k]["overload_hours"] += r["duration_hours"]
            out_fm[k]["overload_count"] += 1

    monthly_panel = []
    by_feeder_months = defaultdict(list)
    for (fn, m), er in sorted(energy.items()):
        f = feeders[fn]
        b = bill_fm[(fn, m)]
        o = out_fm[(fn, m)]
        sup = er["energy_supplied_kwh"]
        bil = er["energy_billed_kwh"]
        unbil = max(0.0, sup - bil)
        loss_pct = (unbil / sup * 100.0) if sup > 0 else 0.0
        coll_pct = (b["paid"] / b["billed"] * 100.0) if b["billed"] > 0 else 0.0
        unpaid = max(0.0, b["billed"] - b["paid"])
        loading_pct = (er["peak_load_kw"] / f["capacity_kw"] * 100.0) if f["capacity_kw"] > 0 else 0.0

        row = {
            "feeder_id": f["feeder_id"],
            "feeder_name": fn,
            "region": f["region"],
            "month": m,
            "energy_supplied_kwh": round(sup, 1),
            "energy_billed_kwh": round(bil, 1),
            "unbilled_kwh": round(unbil, 1),
            "loss_pct": round(loss_pct, 2),
            "peak_load_kw": round(er["peak_load_kw"], 1),
            "loading_pct": round(loading_pct, 2),
            "amount_billed_rs": round(b["billed"], 0),
            "amount_paid_rs": round(b["paid"], 0),
            "unpaid_rs": round(unpaid, 0),
            "collection_rate_pct": round(coll_pct, 2),
            "outage_count": o["count"],
            "outage_hours": round(o["hours"], 2),
            "overload_outage_hours": round(o["overload_hours"], 2),
            "flags": ";".join(er["flags"]),
        }
        monthly_panel.append(row)
        by_feeder_months[fn].append(row)

    summaries = []
    for fn, f in sorted(feeders.items(), key=lambda kv: kv[1]["feeder_id"]):
        ms = sorted(by_feeder_months[fn], key=lambda x: x["month"])
        tot_sup = sum(x["energy_supplied_kwh"] for x in ms)
        tot_bil = sum(x["energy_billed_kwh"] for x in ms)
        tot_unbil = max(0.0, tot_sup - tot_bil)
        loss_pct = tot_unbil / tot_sup * 100.0 if tot_sup > 0 else 0.0

        tot_amt_bil = sum(x["amount_billed_rs"] for x in ms)
        tot_amt_paid = sum(x["amount_paid_rs"] for x in ms)
        tot_unpaid = max(0.0, tot_amt_bil - tot_amt_paid)
        coll_pct = tot_amt_paid / tot_amt_bil * 100.0 if tot_amt_bil > 0 else 0.0

        eff_tariff = tot_amt_bil / tot_bil if tot_bil > 0 else 0.0
        unbilled_value_rs = tot_unbil * eff_tariff
        financial_leakage_rs = unbilled_value_rs + tot_unpaid

        tot_out_cnt = sum(x["outage_count"] for x in ms)
        tot_out_hrs = sum(x["outage_hours"] for x in ms)
        tot_ovl_hrs = sum(x["overload_outage_hours"] for x in ms)
        max_loading = max(x["loading_pct"] for x in ms)
        avg_loading = statistics.mean(x["loading_pct"] for x in ms)
        months_over_90 = sum(1 for x in ms if x["loading_pct"] >= 90.0)

        h1_sup = sum(x["energy_supplied_kwh"] for x in ms[:6])
        h1_bil = sum(x["energy_billed_kwh"] for x in ms[:6])
        h2_sup = sum(x["energy_supplied_kwh"] for x in ms[6:])
        h2_bil = sum(x["energy_billed_kwh"] for x in ms[6:])
        h1_loss = (h1_sup - h1_bil) / h1_sup * 100.0
        h2_loss = (h2_sup - h2_bil) / h2_sup * 100.0
        loss_trend_pp = h2_loss - h1_loss

        consumer_outage_hrs = f["consumer_count"] * tot_out_hrs

        issues = []
        if loss_pct >= 25.0:
            issues.append("High Energy Loss")
        if coll_pct <= 78.0:
            issues.append("Low Payment Recovery")
        if tot_ovl_hrs >= 25.0 or max_loading >= 100.0:
            issues.append("Transformer Overload")
        primary_issue = " + ".join(issues) if issues else "Moderate / Stable"

        summaries.append({
            "feeder_id": f["feeder_id"],
            "feeder_name": fn,
            "region": f["region"],
            "consumer_types": f["consumer_types"],
            "consumer_count": f["consumer_count"],
            "capacity_kva": f["capacity_kva"],
            "capacity_kw": f["capacity_kw"],
            "energy_supplied_kwh": round(tot_sup, 1),
            "energy_billed_kwh": round(tot_bil, 1),
            "unbilled_kwh": round(tot_unbil, 1),
            "loss_pct": round(loss_pct, 2),
            "eff_tariff_rs_kwh": round(eff_tariff, 2),
            "unbilled_value_rs": round(unbilled_value_rs, 0),
            "amount_billed_rs": round(tot_amt_bil, 0),
            "amount_paid_rs": round(tot_amt_paid, 0),
            "unpaid_rs": round(tot_unpaid, 0),
            "collection_rate_pct": round(coll_pct, 2),
            "unpaid_pct": round(100.0 - coll_pct, 2),
            "financial_leakage_rs": round(financial_leakage_rs, 0),
            "outage_count": tot_out_cnt,
            "outage_hours": round(tot_out_hrs, 2),
            "overload_outage_hours": round(tot_ovl_hrs, 2),
            "peak_loading_pct": round(max_loading, 2),
            "avg_loading_pct": round(avg_loading, 2),
            "months_over_90pct_load": months_over_90,
            "loss_trend_pp": round(loss_trend_pp, 2),
            "consumer_outage_hours": round(consumer_outage_hrs, 0),
            "primary_issue": primary_issue,
        })

    def norm_list(vals):
        lo, hi = min(vals), max(vals)
        return [(v - lo) / (hi - lo) if hi > lo else 0.0 for v in vals]

    n_leak = norm_list([s["financial_leakage_rs"] for s in summaries])
    n_loss = norm_list([s["loss_pct"] for s in summaries])
    n_unp = norm_list([s["unpaid_pct"] for s in summaries])
    n_ovl = norm_list([s["overload_outage_hours"] for s in summaries])
    n_load = norm_list([s["peak_loading_pct"] for s in summaries])

    for i, s in enumerate(summaries):
        score = (
            0.30 * n_leak[i]
            + 0.20 * n_loss[i]
            + 0.15 * n_unp[i]
            + 0.20 * n_ovl[i]
            + 0.15 * n_load[i]
        ) * 100.0
        s["priority_score"] = round(score, 2)

    return summaries, monthly_panel, bill_f_tariff, out_f_cause


def evaluate_plan(plan_def, summaries):
    """Evaluate a portfolio under Low, Mid, and High effectiveness scenarios."""
    by_name = {s["feeder_name"]: s for s in summaries}
    total_cost_m = 0.0
    regions_covered = set()
    feeder_details = []

    totals = {
        sc: {"cash_rs": 0.0, "unbilled_rs": 0.0, "unpaid_rs": 0.0, "unbilled_kwh": 0.0, "overload_hrs_cut": 0.0}
        for sc in ("low", "mid", "high")
    }

    for alloc in plan_def["allocations"]:
        fn = alloc["feeder_name"]
        opts = alloc["options"]
        # Validate constraint: cannot combine smart_meter and community on same feeder
        assert not ("smart_meter" in opts and "community" in opts), f"Invalid combo on {fn}"
        s = by_name[fn]
        regions_covered.add(s["region"])
        cost_m = sum(OPTIONS[o]["cost_m"] for o in opts)
        total_cost_m += cost_m

        f_eff = {}
        for sc in ("low", "mid", "high"):
            u_rs = s["unbilled_value_rs"] * OPTIONS["anti_theft"][sc] if "anti_theft" in opts else 0.0
            u_kwh = s["unbilled_kwh"] * OPTIONS["anti_theft"][sc] if "anti_theft" in opts else 0.0
            p_rs = 0.0
            if "smart_meter" in opts:
                p_rs = s["unpaid_rs"] * OPTIONS["smart_meter"][sc]
            elif "community" in opts:
                p_rs = s["unpaid_rs"] * OPTIONS["community"][sc]
            ovl_cut = s["overload_outage_hours"] * OPTIONS["transformer"][sc] if "transformer" in opts else 0.0

            totals[sc]["unbilled_rs"] += u_rs
            totals[sc]["unpaid_rs"] += p_rs
            totals[sc]["cash_rs"] += u_rs + p_rs
            totals[sc]["unbilled_kwh"] += u_kwh
            totals[sc]["overload_hrs_cut"] += ovl_cut
            f_eff[sc] = {
                "cash_rs": round(u_rs + p_rs, 0),
                "unbilled_kwh_saved": round(u_kwh, 0),
                "overload_hrs_cut": round(ovl_cut, 2),
            }

        # Expected post-investment metrics (mid scenario) for feeder
        exp_loss_pct = round(s["loss_pct"] * (1.0 - (OPTIONS["anti_theft"]["mid"] if "anti_theft" in opts else 0.0)), 2)
        unp_rec_rate = OPTIONS["smart_meter"]["mid"] if "smart_meter" in opts else (OPTIONS["community"]["mid"] if "community" in opts else 0.0)
        exp_coll_pct = round(s["collection_rate_pct"] + (100.0 - s["collection_rate_pct"]) * unp_rec_rate, 2)
        exp_ovl_hrs = round(s["overload_outage_hours"] - f_eff["mid"]["overload_hrs_cut"], 2)
        exp_out_hrs = round(s["outage_hours"] - f_eff["mid"]["overload_hrs_cut"], 2)

        feeder_details.append({
            "feeder_id": s["feeder_id"],
            "feeder_name": fn,
            "region": s["region"],
            "options": opts,
            "option_names": [OPTIONS[o]["name"] for o in opts],
            "cost_m": cost_m,
            "reason": alloc["reason"],
            "effects": f_eff,
            "expected_mid": {
                "loss_pct": exp_loss_pct,
                "collection_rate_pct": exp_coll_pct,
                "overload_outage_hours": exp_ovl_hrs,
                "outage_hours": exp_out_hrs,
            },
        })

    assert total_cost_m <= plan_def["budget_limit_m"] + 1e-6, f"Budget exceeded: {total_cost_m} > {plan_def['budget_limit_m']}"

    summary_scenarios = {}
    for sc in ("low", "mid", "high"):
        cash_m = totals[sc]["cash_rs"] / 1e6
        payback = round(total_cost_m / cash_m, 2) if cash_m > 0 else None
        summary_scenarios[sc] = {
            "annual_cash_recovered_m": round(cash_m, 2),
            "unbilled_recovered_m": round(totals[sc]["unbilled_rs"] / 1e6, 2),
            "unpaid_recovered_m": round(totals[sc]["unpaid_rs"] / 1e6, 2),
            "unbilled_kwh_saved": round(totals[sc]["unbilled_kwh"], 0),
            "overload_hours_cut": round(totals[sc]["overload_hrs_cut"], 2),
            "payback_years": payback,
        }

    return {
        "id": plan_def["id"],
        "name": plan_def["name"],
        "budget_limit_m": plan_def["budget_limit_m"],
        "total_cost_m": total_cost_m,
        "regions_covered": sorted(regions_covered),
        "all_4_regions_covered": len(regions_covered) == 4,
        "feeders_selected_count": len(feeder_details),
        "scenarios": summary_scenarios,
        "allocations": feeder_details,
    }


def compute_stats_and_regions(summaries):
    """Compute company KPIs, regional spreads, and correlation tests."""
    tot_sup = sum(s["energy_supplied_kwh"] for s in summaries)
    tot_bil = sum(s["energy_billed_kwh"] for s in summaries)
    tot_ab = sum(s["amount_billed_rs"] for s in summaries)
    tot_ap = sum(s["amount_paid_rs"] for s in summaries)
    tot_unbil_rs = sum(s["unbilled_value_rs"] for s in summaries)
    tot_unpaid_rs = sum(s["unpaid_rs"] for s in summaries)
    tot_out = sum(s["outage_hours"] for s in summaries)
    tot_ovl = sum(s["overload_outage_hours"] for s in summaries)
    tot_cons = sum(s["consumer_count"] for s in summaries)

    company = {
        "total_feeders": len(summaries),
        "total_consumers": tot_cons,
        "energy_supplied_mwh": round(tot_sup / 1000.0, 2),
        "energy_billed_mwh": round(tot_bil / 1000.0, 2),
        "company_loss_pct": round((tot_sup - tot_bil) / tot_sup * 100.0, 2),
        "company_collection_pct": round(tot_ap / tot_ab * 100.0, 2),
        "unbilled_value_m": round(tot_unbil_rs / 1e6, 2),
        "unpaid_bills_m": round(tot_unpaid_rs / 1e6, 2),
        "total_leakage_m": round((tot_unbil_rs + tot_unpaid_rs) / 1e6, 2),
        "total_outage_hours": round(tot_out, 2),
        "overload_outage_hours": round(tot_ovl, 2),
    }

    regions = []
    for reg in ["Central", "Industrial", "Suburban", "Rural"]:
        rs = [s for s in summaries if s["region"] == reg]
        r_sup = sum(x["energy_supplied_kwh"] for x in rs)
        r_bil = sum(x["energy_billed_kwh"] for x in rs)
        r_ab = sum(x["amount_billed_rs"] for x in rs)
        r_ap = sum(x["amount_paid_rs"] for x in rs)
        losses = [x["loss_pct"] for x in rs]
        colls = [x["collection_rate_pct"] for x in rs]
        ovls = [x["overload_outage_hours"] for x in rs]
        regions.append({
            "region": reg,
            "feeder_count": len(rs),
            "consumers": sum(x["consumer_count"] for x in rs),
            "weighted_loss_pct": round((r_sup - r_bil) / r_sup * 100.0, 2),
            "avg_loss_pct": round(statistics.mean(losses), 2),
            "min_loss_pct": round(min(losses), 2),
            "max_loss_pct": round(max(losses), 2),
            "weighted_collection_pct": round(r_ap / r_ab * 100.0, 2),
            "avg_collection_pct": round(statistics.mean(colls), 2),
            "min_collection_pct": round(min(colls), 2),
            "max_collection_pct": round(max(colls), 2),
            "total_leakage_m": round(sum(x["financial_leakage_rs"] for x in rs) / 1e6, 2),
            "total_outage_hours": round(sum(x["outage_hours"] for x in rs), 2),
            "total_overload_hours": round(sum(ovls), 2),
            "avg_overload_hours": round(statistics.mean(ovls), 2),
            "min_overload_hours": round(min(ovls), 2),
            "max_overload_hours": round(max(ovls), 2),
            "avg_loss_trend_pp": round(statistics.mean(x["loss_trend_pp"] for x in rs), 2),
        })

    r1, p1 = pearson_r_and_p([s["peak_loading_pct"] for s in summaries], [s["overload_outage_hours"] for s in summaries])
    r2, p2 = pearson_r_and_p([s["peak_loading_pct"] for s in summaries], [s["outage_hours"] for s in summaries])
    r3, p3 = pearson_r_and_p([s["loss_pct"] for s in summaries], [s["unpaid_pct"] for s in summaries])

    stats_tests = [
        {"pair": "Peak Loading % vs Overload Outage Hours", "pearson_r": r1, "p_value": p1, "interpretation": "Strong positive linear association; overloaded transformers experience significantly more overload outages."},
        {"pair": "Peak Loading % vs Total Outage Hours", "pearson_r": r2, "p_value": p2, "interpretation": "Moderate-strong positive association; overload is a major but not the sole driver of total outages (storms/maintenance also matter)."},
        {"pair": "Energy Loss % vs Unpaid Bill %", "pearson_r": r3, "p_value": p3, "interpretation": "Strong co-occurrence, NOT proof of causation: both tend to cluster in under-served/weakly enforced feeders, with notable exceptions (e.g., Library, Dry Port)."},
    ]
    return company, regions, stats_tests


def main():
    # Run PRE-MEMO (baseline)
    f0, e0, b0, o0, a0 = clean_all_data(apply_rural_memo_fix=False)
    sum0, mp0, bt0, oc0 = engineer_features(f0, e0, b0, o0)
    comp0, reg0, st0 = compute_stats_and_regions(sum0)
    plan_pre_a = evaluate_plan(PRE_MEMO_PLAN_A, sum0)
    plan_pre_b = evaluate_plan(PRE_MEMO_PLAN_B, sum0)

    # Run POST-MEMO (after Rural Sep-Dec 14% metering correction)
    f1, e1, b1, o1, a1 = clean_all_data(apply_rural_memo_fix=True)
    sum1, mp1, bt1, oc1 = engineer_features(f1, e1, b1, o1)
    comp1, reg1, st1 = compute_stats_and_regions(sum1)
    plan_post_a = evaluate_plan(POST_MEMO_PLAN_A, sum1)
    plan_post_b = evaluate_plan(POST_MEMO_PLAN_B, sum1)

    # Annotate post-memo summaries with selection status & expected post-investment values
    pre_sel = {a["feeder_name"]: a for a in plan_pre_a["allocations"]}
    post_sel = {a["feeder_name"]: a for a in plan_post_a["allocations"]}
    pre_by_name = {s["feeder_name"]: s for s in sum0}

    for s in sum1:
        fn = s["feeder_name"]
        s["prememo_loss_pct"] = pre_by_name[fn]["loss_pct"]
        s["prememo_priority_score"] = pre_by_name[fn]["priority_score"]
        s["prememo_unbilled_value_rs"] = pre_by_name[fn]["unbilled_value_rs"]
        if fn in post_sel:
            a = post_sel[fn]
            s["selected_post"] = True
            s["selected_options"] = ", ".join(a["option_names"])
            s["selected_option_keys"] = a["options"]
            s["allocated_cost_m"] = a["cost_m"]
            s["selection_reason"] = a["reason"]
            s["expected_loss_pct"] = a["expected_mid"]["loss_pct"]
            s["expected_collection_rate_pct"] = a["expected_mid"]["collection_rate_pct"]
            s["expected_overload_outage_hours"] = a["expected_mid"]["overload_outage_hours"]
            s["expected_outage_hours"] = a["expected_mid"]["outage_hours"]
            if fn not in pre_sel:
                s["plan_change"] = "Entered"
            elif pre_sel[fn]["options"] != a["options"]:
                s["plan_change"] = "Scaled Back"
            else:
                s["plan_change"] = "Kept"
        else:
            s["selected_post"] = False
            s["selected_options"] = "None"
            s["selected_option_keys"] = []
            s["allocated_cost_m"] = 0.0
            s["selection_reason"] = "Not funded under Rs 70M limit; monitored for Phase 2."
            s["expected_loss_pct"] = s["loss_pct"]
            s["expected_collection_rate_pct"] = s["collection_rate_pct"]
            s["expected_overload_outage_hours"] = s["overload_outage_hours"]
            s["expected_outage_hours"] = s["outage_hours"]
            s["plan_change"] = "Left Plan" if fn in pre_sel else "Not Selected"

    # Export trusted CSV files
    write_csv("clean_feeder_summary.csv", sum1, list(sum1[0].keys()))
    write_csv("clean_feeder_summary_prememo.csv", sum0, list(sum0[0].keys()))
    write_csv("clean_monthly_panel.csv", mp1, list(mp1[0].keys()))
    write_csv("audit_log.csv", a1, ["dataset", "issue", "action", "records_affected"])

    billing_rows = [
        {
            "feeder_name": r["feeder_name"],
            "month": r["month"],
            "tariff_category": r["tariff_category"],
            "amount_billed_rs": r["amount_billed_rs"],
            "amount_paid_rs": r["amount_paid_rs"],
            "imputed": r["imputed"],
        }
        for r in sorted(b1.values(), key=lambda x: (x["feeder_name"], x["month"], x["tariff_category"]))
    ]
    write_csv("clean_billing_summary.csv", billing_rows, list(billing_rows[0].keys()))

    outage_rows = [
        {
            "outage_id": r["outage_id"],
            "feeder_name": r["feeder_name"],
            "month": r["month"],
            "start_time": r["start_time"].strftime("%Y-%m-%d %H:%M"),
            "restoration_time": r["restoration_time"].strftime("%Y-%m-%d %H:%M"),
            "duration_hours": r["duration_hours"],
            "reported_cause": r["reported_cause"],
            "flag": r["flag"],
        }
        for r in sorted(o1.values(), key=lambda x: x["outage_id"])
    ]
    write_csv("clean_outage_logs.csv", outage_rows, list(outage_rows[0].keys()))

    # Prepare unified data bundle for Stage 2 & Stage 3 HTML visuals
    monthly_by_feeder = defaultdict(list)
    for row in mp1:
        monthly_by_feeder[row["feeder_name"]].append({
            "month": row["month"],
            "sup": row["energy_supplied_kwh"],
            "bil": row["energy_billed_kwh"],
            "loss": row["loss_pct"],
            "coll": row["collection_rate_pct"],
            "load": row["loading_pct"],
            "out_h": row["outage_hours"],
            "ovl_h": row["overload_outage_hours"],
            "flags": row["flags"],
        })

    tariff_by_feeder = {}
    for fn, tdict in bt1.items():
        tariff_by_feeder[fn] = {
            tc: {"billed": round(v["billed"], 0), "paid": round(v["paid"], 0)}
            for tc, v in sorted(tdict.items())
        }

    causes_by_feeder = {}
    for fn, cdict in oc1.items():
        causes_by_feeder[fn] = {c: round(h, 2) for c, h in sorted(cdict.items())}

    field_notes = load_csv("field_notes.csv")

    bundle = {
        "generated_at": "2026-12-02",
        "options": OPTIONS,
        "audit_log": a1,
        "field_notes": field_notes,
        "prememo": {
            "company": comp0,
            "regions": reg0,
            "stats_tests": st0,
            "plan_a": plan_pre_a,
            "plan_b": plan_pre_b,
        },
        "postmemo": {
            "company": comp1,
            "regions": reg1,
            "stats_tests": st1,
            "plan_a": plan_post_a,
            "plan_b": plan_post_b,
        },
        "feeders": sum1,
        "monthly_by_feeder": dict(monthly_by_feeder),
        "tariff_by_feeder": tariff_by_feeder,
        "causes_by_feeder": causes_by_feeder,
    }

    with open(os.path.join(OUT_DIR, "analysis_results.json"), "w", encoding="utf-8") as f:
        json.dump(bundle, f, indent=2)

    with open(os.path.join(OUT_DIR, "dashboard_data.js"), "w", encoding="utf-8") as f:
        f.write("window.CITYLIGHT_DATA = ")
        json.dump(bundle, f)
        f.write(";\n")

    # Print executive summary of all 4 plans
    print("=== PIPELINE COMPLETE: EXPORTS WRITTEN TO output/ ===")
    for p in (plan_pre_a, plan_pre_b, plan_post_a, plan_post_b):
        print(f"\n{p['name']}")
        print(f"  Cost: Rs {p['total_cost_m']:.1f}M / Rs {p['budget_limit_m']:.1f}M | Feeders: {p['feeders_selected_count']} | Regions: {', '.join(p['regions_covered'])}")
        for sc in ("low", "mid", "high"):
            s = p["scenarios"][sc]
            print(f"  {sc.upper():4s}: Cash Rs {s['annual_cash_recovered_m']:6.2f}M/yr | Payback {s['payback_years']} yr | Overload Cut {s['overload_hours_cut']:5.1f}h | kWh Saved {s['unbilled_kwh_saved']:,.0f}")


if __name__ == "__main__":
    main()
