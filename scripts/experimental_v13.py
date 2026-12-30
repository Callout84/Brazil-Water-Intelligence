"""Read-only experimental diagnostics for the frozen ANA/SAR and Ridge ledger.

No fitting; no external observations; no changes to the official dashboard, model
registry, forecasts, metrics, Gold, SQLite or operating recommendations. Run from
any directory: python scripts/experimental_v13.py. The only output is a separate
JSON report in docs. This demonstration never certifies forecast coverage.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import hashlib
import json
import math
import statistics as stats
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D1, D7 = timedelta(days=1), timedelta(days=7)
SEASONS = ("DJF", "MAM", "JJA", "SON")
ALPHA = 0.10
CALIBRATION_TARGET_END = date(2026, 5, 31)
ASSESSMENT_ORIGIN_START = date(2026, 6, 1)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def group_season(month):
    return SEASONS[(month % 12) // 3]


def summary_errors(records):
    errors = [x["ridge_error_pp"] for x in records]
    baseline = [x["persistence_error_pp"] for x in records]
    if not errors:
        raise ValueError("empty error sample")
    return {
        "n": len(errors),
        "first_target": records[0]["target"].isoformat(),
        "last_target": records[-1]["target"].isoformat(),
        "ridge_mae_pp": stats.mean(abs(x) for x in errors),
        "ridge_rmse_pp": math.sqrt(stats.mean(x*x for x in errors)),
        "ridge_bias_pp_forecast_minus_actual": stats.mean(errors),
        "persistence_mae_pp": stats.mean(abs(x) for x in baseline),
        "persistence_rmse_pp": math.sqrt(stats.mean(x*x for x in baseline)),
    }


def finite_sample_radius(records):
    """Absolute-residual order statistic; no exchangeability guarantee here."""
    errors = sorted(abs(r["ridge_error_pp"]) for r in records)
    k = math.ceil((len(errors) + 1) * (1 - ALPHA))
    if k > len(errors):
        raise ValueError("insufficient calibration rows")
    return errors[k - 1], k


def coverage(records, radius):
    if not records:
        raise ValueError("empty assessment sample")
    covered = sum(abs(r["ridge_error_pp"]) <= radius for r in records)
    return {"n": len(records), "n_covered": covered, "fraction_covered": covered/len(records)}


def bins_and_psi(ref, current):
    """Descriptive PSI using reference quintiles; pseudocount 0.5 each bin."""
    edges = stats.quantiles(ref, n=5, method="inclusive")
    if len(set(edges)) != 4:
        raise ValueError("degenerate reference cutpoints; PSI not calculated")
    def freqs(values):
        counts = [0]*5
        for v in values:
            counts[bisect.bisect_right(edges, v)] += 1
        return counts, [(c+0.5)/(len(values)+2.5) for c in counts]
    ref_count, a = freqs(ref)
    current_count, b = freqs(current)
    return {
        "n_reference": len(ref), "n_assessment": len(current),
        "cutpoints_pct": edges, "counts_reference": ref_count,
        "counts_assessment": current_count,
        "psi_descriptive": sum((q-p)*math.log(q/p) for p,q in zip(a,b)),
        "mean_reference_pct": stats.mean(ref), "mean_assessment_pct": stats.mean(current),
    }


def rank(values):
    """Average ranks for ties; suitable for descriptive Spearman correlation."""
    idx = sorted(range(len(values)), key=lambda i: values[i])
    ranks, pos = [0.0]*len(values), 0
    while pos < len(idx):
        stop = pos + 1
        while stop < len(idx) and values[idx[stop]] == values[idx[pos]]:
            stop += 1
        r = ((pos+1) + stop)/2
        for i in idx[pos:stop]:
            ranks[i] = r
        pos = stop
    return ranks


def correlations(pairs):
    x, y = zip(*pairs)
    return {
        "n": len(pairs),
        "pearson_r": stats.correlation(x, y),
        "spearman_rho_average_ties": stats.correlation(rank(x), rank(y)),
    }


def run(root):
    gold, ledger = root/"data/gold/observations.csv", root/"data/gold/mlops.json"
    before = {p.name: digest(p) for p in (gold, ledger)}
    with gold.open(encoding="utf-8-sig", newline="") as f:
        obs = list(csv.DictReader(f))
    m = json.loads(ledger.read_text(encoding="utf-8"))
    if m["dataset_sha256"] != before[gold.name] or m["active_model"] != "ridge" or str(m["active_version"]) != "2":
        raise ValueError("Expected frozen Gold and Ridge v2")
    by_res = defaultdict(dict)
    for r in obs:
        d = date.fromisoformat(r["date"])
        if d in by_res[r["reservoir_id"]]:
            raise ValueError("Duplicate key")
        by_res[r["reservoir_id"]][d] = r
    system = {d: float(r["volume_pct"]) for d,r in by_res["sys"].items()}
    records = []
    for r in m["predictions"]:
        if r["kind"] != "historical_replay":
            continue
        o, t = date.fromisoformat(r["origin"]), date.fromisoformat(r["target"])
        if t-o != D7 or str(r["version"]) != "2" or abs(system[t]-float(r["actual_pct"])) >= 1e-6:
            raise ValueError("Invalid frozen replay row")
        records.append({
            "origin": o, "target": t,
            "ridge_error_pp": float(r["forecast_pct"])-float(r["actual_pct"]),
            "persistence_error_pp": system[o]-system[t],
        })
    records.sort(key=lambda r:r["target"])
    if len(records) != 358 or len({r["target"] for r in records}) != 358:
        raise ValueError("Unexpected replay count")
    full = summary_errors(records)
    for model, prefix in (("ridge", "ridge"), ("persistencia", "persistence")):
        metric = next(x for x in m["metrics"] if x["model"] == model and x["phase"] == "holdout")
        for k in ("mae", "rmse"):
            if abs(full[f"{prefix}_{k}_pp"] - metric[k]) >= 1e-7:
                raise ValueError("Metric divergence")

    # Monthly/seasonal groups use TARGET dates, not origin dates.
    month_error = {f"{i:02}":summary_errors([x for x in records if x["target"].month==i]) for i in range(1,13)}
    season_error = {s:summary_errors([r for r in records if group_season(r["target"].month)==s]) for s in SEASONS}
    calibration = [r for r in records if r["target"] <= CALIBRATION_TARGET_END]
    assessment = [r for r in records if r["origin"] >= ASSESSMENT_ORIGIN_START]
    assert max(r["target"] for r in calibration) < min(r["origin"] for r in assessment)
    radius, k = finite_sample_radius(calibration)
    excluded = len(records)-len(calibration)-len(assessment)
    interval = {
        "method": "diagnostic absolute residual order statistic; nominal 90%, not calibrated for deployment",
        "calibration": summary_errors(calibration), "assessment": summary_errors(assessment),
        "calibration_max_target": max(r["target"] for r in calibration).isoformat(),
        "assessment_min_origin": min(r["origin"] for r in assessment).isoformat(),
        "embargoed_rows": excluded, "order_statistic_rank_one_based": k,
        "diagnostic_radius_pp": radius, "diagnostic_width_pp": 2*radius,
        "empirical_coverage_assessment": coverage(assessment,radius),
        "monthly_coverage_assessment": {
            f"{i:02}":coverage([r for r in assessment if r["target"].month==i], radius)
            for i in sorted({r["target"].month for r in assessment})
        },
        "independent_deployment_validation": False, "publish_forecast_interval": False,
        "reason": "Champion approval used full original holdout; replay rows overlap at D+7; one calibration half-year and one assessment half-year do not establish stable seasonal/exchangeability assumptions."
    }

    ref_end = date.fromisoformat(m["windows"]["fit_end"])
    ref = {d:v for d,v in system.items() if d<=ref_end}
    monthly_season = {}
    for month in range(1,13):
        days = [d for d in sorted(ref) if d.month==month]
        ref_v = [ref[d] for d in days]
        change = [ref[d]-ref[d-D1] for d in days if d-D1 in ref]
        holdout_v = [system[r["target"]] for r in records if r["target"].month==month]
        monthly_season[f"{month:02}"] = {
            "reference_mean_daily_change_pp": stats.mean(change),
            "reference_median_daily_change_pp": stats.median(change),
            **bins_and_psi(ref_v, holdout_v)
        }

    # Local readings only; same day and previous day indexed against change
    # storage(D)-storage(D-1). No cross-reservoir summation/no net balance.
    flows = {}
    for rid, rows in by_res.items():
        if rid=="sys":
            continue
        flow_result = {"name": next(iter(rows.values()))["reservoir"]}
        for flow_field in ("afluencia_m3s", "defluencia_m3s"):
            for lag in (0,1):
                pairs = []
                for d in sorted(rows):
                    pd, flow_d = d-D1, d-timedelta(days=lag)
                    if pd in rows and flow_d in rows and rows[flow_d][flow_field]:
                        dv = float(rows[d]["volume_hm3"])-float(rows[pd]["volume_hm3"])
                        pairs.append((float(rows[flow_d][flow_field]),dv))
                flow_result[f"{flow_field}_lag{lag}_vs_delta_hm3"] = correlations(pairs)
        flows[rid] = flow_result

    if before != {p.name: digest(p) for p in (gold, ledger)}:
        raise ValueError("Input changed during analysis")
    return {
        "status":"exploratory_offline_only",
        "input_sha256":before, "gold_rows":len(obs), "system_days":len(system),
        "full_holdout_recomputed":full, "error_by_target_month":month_error,
        "error_by_target_season":season_error, "temporal_width_diagnostic":interval,
        "seasonal_level_comparison": {
            "reference":"observations through fit_end 2024-11-30 by calendar month",
            "comparison":"historical replay holdout TARGET dates only 2025-12-08 through 2026-11-30",
            "method":"same-month reference quintile bins, 0.5 pseudocount in each bin for PSI; descriptive, no statistical alarm",
            "month":monthly_season,
        },
        "local_flow_associations": {
            "method":"Pearson and Spearman rank correlations between reported flow on D or D-1 and observed volume_hm3(D)-volume_hm3(D-1) in each reservoir",
            "limitations":"SAR does not establish identical sampling times; released downstream excludes transfers; other transfers, withdrawals, evaporation, rainfall and operational decisions omitted. Not causal or a balance; no system flow aggregate.",
            "reservoir":flows
        },
        "external_weather_data_ingested":False,
        "champion_updated":False,
        "gold_and_ledger_unchanged":True
    }


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",type=Path,default=ROOT)
    args=parser.parse_args()
    result=run(args.root)
    out=args.root/"docs/experimental_v13_results.json"
    out.write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
    print(f"Wrote {out}: diagnostic only; frozen Gold/ledger unchanged.")
