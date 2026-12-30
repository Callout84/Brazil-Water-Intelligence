"""Fail-closed contract for v1.4's separate meteorological admission gate.

The release has no admitted weather observations. This verifies its public
governance snapshot; it is not a downloader, ingestion job or automatic approval.
"""
import argparse,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REQUIRED_CHECKS=("documentation","access","redistribution","historical_coverage","station_coordinates",
                 "basin_representativeness","time_alignment","data_quality","forecast_availability")
SERIES=("precipitation_daily_mm","precipitation_7d_mm","precipitation_15d_mm","precipitation_30d_mm","temperature_c")
STATES={"pass","partial","blocked","not_tested"}

def reviewable_source(source):
    """Only an eligibility signal for human scientific review, never approval."""
    checks=source.get("checks",{})
    return all(checks.get(key)=="pass" for key in REQUIRED_CHECKS)

def validate_blocked_gate(gate):
    if gate.get("status")!="blocked" or gate.get("forecast_use") is not False:
        raise ValueError("v1.4 weather integration must remain blocked")
    if gate.get("admitted_station_count")!=0 or gate.get("admitted_observation_count")!=0:
        raise ValueError("No station or observation was admitted")
    if gate.get("admitted_stations")!=[]:
        raise ValueError("Unexpected admitted stations")
    if gate.get("available_series")!={key:None for key in SERIES}:
        raise ValueError("Unavailable weather variables must remain JSON null, not zero or synthetic")
    sources=gate.get("sources",[])
    if {x.get("id") for x in sources}!={"ana","inmet","cemaden"} or len(sources)!=3:
        raise ValueError("Source investigation scope mismatch")
    for src in sources:
        if src.get("status")!="blocked" or not src.get("reason") or not src.get("links"):
            raise ValueError("Each blocked source must document why and provide source references")
        checks=src.get("checks",{})
        if set(checks)!=set(REQUIRED_CHECKS) or not all(v in STATES for v in checks.values()):
            raise ValueError("Incomplete or invalid source admission checklist")
        if reviewable_source(src):
            raise ValueError("Unexpected all-pass candidate; require separate evidence and human review before changing v1.4 contract")
    if gate.get("ingestion_audit",{}).get("state")!="not_executed_no_admitted_data":
        raise ValueError("Must not report ingestion/QA as executed")
    for name in ("rows_ingested","rows_valid","rows_missing","rows_rejected","rows_duplicated"):
        if gate["ingestion_audit"].get(name) is not None:
            raise ValueError("Missing, rejected, duplicate counts remain unknown without an ingestion")
    return True

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--file",type=Path,default=ROOT/"data/analytical_v14/meteorology_gate.json")
    args=p.parse_args()
    validate_blocked_gate(json.loads(args.file.read_text(encoding="utf-8")))
    print("Meteorology gate valid: no weather variables, stations or observations admitted; forecasting remains blocked.")
if __name__=="__main__":main()
