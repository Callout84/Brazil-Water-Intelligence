"""Independent checks for separate v1.4 EDA and fail-closed weather gate."""
import copy
import csv
import datetime as dt
import hashlib
import json
import sqlite3
import statistics
from pathlib import Path

import pytest

from scripts.eda_v14 import run, write_exports, reference, rank, corr
from scripts.meteorology_v14 import validate_blocked_gate, reviewable_source, REQUIRED_CHECKS

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data/analytical_v14"


@pytest.fixture(scope="module")
def snapshot():
    return json.loads((DATA/"eda.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def gold():
    with (ROOT/"data/gold/observations.csv").open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def test_eda_reproduces_frozen_snapshot_without_touching_gold(snapshot,tmp_path):
    protected=[ROOT/"data/gold/observations.csv",ROOT/"data/gold/water.sqlite",ROOT/"data/gold/mlops.json"]
    before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    result=run(ROOT)
    assert result==snapshot
    write_exports(result,tmp_path)
    for name in ("eda.json","reservoir_summary.csv","period_summary.csv","low_episode.csv","snapshot_change.csv","flow_correlation.csv"):
        assert (tmp_path/name).read_bytes()==(DATA/name).read_bytes()
    assert {p:hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}==before


def test_eda_summary_seasons_and_months_independent(snapshot,gold):
    assert snapshot["observations_rows"]==len(gold)==16280
    assert set(snapshot["reservoirs"])=={r["reservoir"] for r in gold}
    for name,v in snapshot["reservoirs"].items():
        rows=[r for r in gold if r["reservoir"]==name]
        pct=[float(r["volume_pct"]) for r in rows]
        hm3=[float(r["volume_hm3"]) for r in rows]
        assert v["summary"]["n"]==len(pct)==3256
        assert v["summary"]["mean_pct"]==pytest.approx(sum(pct)/len(pct))
        assert v["summary"]["mean_hm3"]==pytest.approx(sum(hm3)/len(hm3))
        assert v["summary"]["min_pct"]==min(pct) and v["summary"]["max_pct"]==max(pct)
        for month in v["monthly"]:
            selected=[float(r["volume_pct"]) for r in rows if int(r["date"][5:7])==month["month"]]
            assert month["n"]==len(selected)
            assert month["mean_pct"]==pytest.approx(sum(selected)/len(selected))
        seasons={"DJF":{12,1,2},"MAM":{3,4,5},"JJA":{6,7,8},"SON":{9,10,11}}
        for s in v["seasons"]:
            selected=[float(r["volume_pct"]) for r in rows if int(r["date"][5:7]) in seasons[s["season"]]]
            assert s["n"]==len(selected)
            assert s["mean_pct"]==pytest.approx(sum(selected)/len(selected))
        assert sum(s["n"] for s in v["seasons"])==3256


def test_eda_calendar_and_exact_changes(snapshot,gold):
    lookup={(r["reservoir"],r["date"]):r for r in gold}
    assert reference(dt.date(2024,2,29),"12m")==dt.date(2023,2,28)
    for name,v in snapshot["reservoirs"].items():
        last=v["latest"]["date"];now=lookup[(name,last)]
        for x in v["latest"]["changes"]:
            d=dt.date.fromisoformat(last)
            ref=dt.date(2025,11,30) if x["span"]=="12m" else d-dt.timedelta(days=int(x["span"]))
            assert ref.isoformat()==x["reference_date"]
            prior=lookup[(name,x["reference_date"])]
            expected=float(now["volume_pct"])-float(prior["volume_pct"])
            assert x["pp"]==pytest.approx(expected)
            assert x["hm3"]==pytest.approx(float(now["volume_hm3"])-float(prior["volume_hm3"]))
            assert x["relative_pct"]==pytest.approx(100*expected/float(prior["volume_pct"]))


def test_low_days_and_episodes_reconciled(snapshot,gold):
    for name,v in snapshot["reservoirs"].items():
        vals={r["date"]:float(r["volume_pct"]) for r in gold if r["reservoir"]==name}
        low=v["low_reference"]
        assert low["threshold_pct"]==pytest.approx(statistics.quantiles(list(vals.values()),n=10,method="inclusive")[0])
        assert low["n_reference_days"]==len(vals)==3256
        expected={d for d,p in vals.items() if p<=low["threshold_pct"]}
        actual=set()
        for e in low["episodes"]:
            start,end=dt.date.fromisoformat(e["start"]),dt.date.fromisoformat(e["end"])
            days={(start+dt.timedelta(days=i)).isoformat() for i in range((end-start).days+1)}
            assert len(days)==e["n_days"] and not (actual & days)
            assert min(vals[d] for d in days)==e["min_pct"]
            actual |= days
        assert actual==expected and low["n_days"]==len(actual)


def test_flow_lags_only_local_and_descriptive(snapshot,gold):
    assert snapshot["reservoirs"]["Sistema Cantareira"]["flow_associations"]==[]
    assert rank([5,1,5,2])==[3.5,1,3.5,2]
    assert corr([(1,2),(1,3)])["pearson_r"] is None
    for name,v in snapshot["reservoirs"].items():
        if v["reservoir_id"]=="sys":continue
        rows={dt.date.fromisoformat(r["date"]):r for r in gold if r["reservoir"]==name}
        for x in v["flow_associations"]:
            pairs=[]
            for d,r in rows.items():
                prev=rows.get(d-dt.timedelta(days=1));lag=rows.get(d-dt.timedelta(days=x["lag_days"]))
                if prev and lag:pairs.append((float(lag[x["variable"]]),float(r["volume_hm3"])-float(prev["volume_hm3"])))
            a,b=zip(*pairs)
            assert x["n"]==len(pairs)
            assert x["pearson_r"]==pytest.approx(statistics.correlation(a,b))
            assert -1<=x["spearman_rho"]<=1


def test_derived_sqlite_integrity_counts_and_queries(snapshot):
    path=DATA/"eda.sqlite"
    con=sqlite3.connect(f"file:{path}?mode=ro",uri=True)
    try:
        assert con.execute("PRAGMA integrity_check").fetchone()==("ok",)
        assert con.execute("PRAGMA foreign_key_check").fetchall()==[]
        rows=con.execute("SELECT COUNT(*) FROM reservoir_summary").fetchone()[0]
        assert rows==5
        assert con.execute("SELECT COUNT(*) FROM period_summary").fetchone()[0]==80
        assert con.execute("SELECT COUNT(*) FROM snapshot_change").fetchone()[0]==20
        assert con.execute("SELECT COUNT(*) FROM flow_correlation").fetchone()[0]==40
        assert con.execute("SELECT SUM(n_days) FROM low_episode").fetchone()[0]==sum(v["low_reference"]["n_days"] for v in snapshot["reservoirs"].values())
        sql="\n".join(line for line in (ROOT/"sql/eda_v14.sql").read_text().splitlines() if not line.strip().startswith("--"))
        counts=[len(con.execute(stmt).fetchall()) for stmt in sql.split(";") if stmt.strip()]
        assert counts==[6,5,80,20,15,40]
    finally:con.close()


def test_weather_gate_fail_closed_and_not_false_zero():
    gate=json.loads((DATA/"meteorology_gate.json").read_text())
    assert validate_blocked_gate(gate) is True
    assert not any(reviewable_source(s) for s in gate["sources"])
    for change in ("zero","admitted","forecast","counts","incomplete","all_pass"):
        broken=copy.deepcopy(gate)
        if change=="zero":broken["available_series"]["precipitation_daily_mm"]=0.0
        if change=="admitted":broken["admitted_station_count"]=1
        if change=="forecast":broken["forecast_use"]=True
        if change=="counts":broken["ingestion_audit"]["rows_missing"]=0
        if change=="incomplete":broken["sources"][0]["checks"].pop("time_alignment")
        if change=="all_pass":broken["sources"][0]["checks"]={c:"pass" for c in REQUIRED_CHECKS}
        with pytest.raises(ValueError):validate_blocked_gate(broken)


def test_weather_probe_summary_no_raw_and_samples_reconcile():
    e=json.loads((DATA/"meteorology_access_evidence.json").read_text())
    z=e["inmet_zip_sample_quality"]
    assert e["probes"]["INMET_ZIP_2026"]["http"]==206
    assert e["probes"]["CEMADEN_DOWNLOAD_FORM"]["form_captcha_detected"] is True
    assert e["probes"]["CEMADEN_DOWNLOAD_FORM"]["email_field_detected"] is True
    assert len(z["station_samples"])==2 and z["central_directory_records"]==630
    for s in z["station_samples"]:
        assert s["records"]==s["expected_UTC_date_hour_keys"]==8016
        assert s["valid_numeric_nonnegative_nonsentinel_rain_fields"]+s["missing_or_rejected_rain_fields"]==s["records"]
        assert s["duplicate_date_hour_keys"]==s["absent_UTC_date_hour_keys"]==0
        assert s["license_and_basin_unverified"] is True
        assert not any(k in s for k in ("hourly_records","precipitation_values","raw_csv"))
