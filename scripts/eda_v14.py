"""AQUA NEXUS 1.4: read-only SAR EDA, independent analytical tables and exports.

Inputs are frozen, verified Gold observations.csv + metadata.json. No imputation,
rainfall, model fitting, network requests, or modification of original SQLite.
"""
from __future__ import annotations

import argparse
import calendar
import csv
import hashlib
import json
import math
import sqlite3
import statistics as st
import tempfile
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D1 = timedelta(days=1)
SEASONS = ("DJF", "MAM", "JJA", "SON")
IDS = ("29001", "29002", "29003", "29004", "sys")
SPANS = ("7", "15", "30", "12m")
FLOW_LAGS = (0, 1, 7, 15, 30)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def number(value):
    if value in ("", None):
        return None
    v = float(value)
    if not math.isfinite(v):
        raise ValueError("Nonfinite measurement")
    return v


def season(month):
    return SEASONS[(month % 12) // 3]


def reference(d, span):
    if span == "12m":
        year = d.year - 1
        return d.replace(year=year, day=min(d.day, calendar.monthrange(year, d.month)[1]))
    return d - timedelta(days=int(span))


def load(root):
    gold = root / "data/gold/observations.csv"
    meta = json.loads((root / "data/gold/metadata.json").read_text(encoding="utf-8"))
    digest = sha(gold)
    if meta["observations_sha256"] != digest:
        raise ValueError("Gold SHA mismatch")
    with gold.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    by = defaultdict(dict)
    for r in rows:
        rid, d = r["reservoir_id"], date.fromisoformat(r["date"])
        if rid not in IDS or d in by[rid]:
            raise ValueError("Unknown reservoir or duplicate primary key")
        v = dict(r)
        for k in ("volume_pct", "volume_hm3", "capacity_hm3", "cota_m", "afluencia_m3s", "defluencia_m3s"):
            v[k] = number(r[k])
        if v["volume_pct"] is not None and not 0 <= v["volume_pct"] <= 100:
            raise ValueError("Unexpected percentage outside this frozen source range")
        by[rid][d] = v
    if set(by) != set(IDS):
        raise ValueError("Missing expected reservoir series")
    start, end = date.fromisoformat(meta["start"]), date.fromisoformat(meta["end"])
    dates = [start+timedelta(days=i) for i in range((end-start).days+1)]
    if len(rows) != 16280 or any(set(series) != set(dates) for series in by.values()):
        raise ValueError("Unexpected historical coverage; don't silently impute")
    for d in dates:
        component = [by[rid][d]["volume_hm3"] for rid in IDS[:-1]]
        agg = by["sys"][d]
        if abs(sum(component)-agg["volume_hm3"])>1e-7 or abs(100*agg["volume_hm3"]/agg["capacity_hm3"]-agg["volume_pct"])>1e-7:
            raise ValueError("System is not reconciled with component volumes")
        if agg["afluencia_m3s"] is not None or agg["defluencia_m3s"] is not None:
            raise ValueError("System must not claim aggregate flow")
    return by, dates, digest


def stats_for(rows, days):
    """Descriptive daily-level distribution; don't add stored water across dates."""
    values = [(d, rows[d]) for d in sorted(days) if rows[d]["volume_pct"] is not None and rows[d]["volume_hm3"] is not None]
    if not values:
        return {"n":0,"mean_pct":None,"median_pct":None,"mean_hm3":None,"min_pct":None,"max_pct":None,"min_pct_date":None,"max_pct_date":None,"change_daily_mean_pp":None,"change_n":0}
    lo = min(values, key=lambda p:p[1]["volume_pct"])
    hi = max(values, key=lambda p:p[1]["volume_pct"])
    changes = [r["volume_pct"]-rows[d-D1]["volume_pct"] for d,r in values if d-D1 in rows and rows[d-D1]["volume_pct"] is not None]
    return {"n":len(values),"mean_pct":st.mean(r["volume_pct"] for _,r in values),"median_pct":st.median(r["volume_pct"] for _,r in values),
            "mean_hm3":st.mean(r["volume_hm3"] for _,r in values),"min_pct":lo[1]["volume_pct"],"max_pct":hi[1]["volume_pct"],
            "min_pct_date":lo[0].isoformat(),"max_pct_date":hi[0].isoformat(),"change_daily_mean_pp":st.mean(changes) if changes else None,"change_n":len(changes)}


def changes(rows, d):
    current = rows[d]
    out=[]
    for span in SPANS:
        prev_day = reference(d,span)
        prev = rows.get(prev_day,{})
        a,b=current["volume_pct"],prev.get("volume_pct")
        h0,h1=prev.get("volume_hm3"),current["volume_hm3"]
        pp = a-b if a is not None and b is not None else None
        out.append({"span":span,"reference_date":prev_day.isoformat(),"reference_pct":b,"reference_hm3":h0,"pp":pp,
                    "hm3":h1-h0 if h0 is not None and h1 is not None else None,
                    "relative_pct":100*pp/b if b not in (None,0) and pp is not None else None})
    return out


def low_periods(rows, days):
    valid = sorted(r["volume_pct"] for r in rows.values() if r["volume_pct"] is not None)
    p10 = st.quantiles(valid,n=10,method="inclusive")[0]
    episodes=[];active=[]
    for day in days:
        v=rows[day]["volume_pct"]
        if v is not None and v<=p10:
            if active and day-active[-1]!=D1:
                raise ValueError("Episode continuity broken")
            active.append(day)
        elif active:
            episodes.append(active); active=[]
    if active:episodes.append(active)
    result=[]
    for e in episodes:
        vals=[rows[d]["volume_pct"] for d in e]
        min_day=min(e,key=lambda d:rows[d]["volume_pct"])
        result.append({"start":e[0].isoformat(),"end":e[-1].isoformat(),"n_days":len(e),"min_pct":min(vals),"min_pct_date":min_day.isoformat(),"mean_pct":st.mean(vals)})
    return {"method":"p10 descritivo da série histórica inteira (inclusive linear interpolation); não é faixa de risco oficial e não é atributo preditivo",
            "threshold_pct":p10,"n_reference_days":len(valid),"n_days":sum(x["n_days"] for x in result),"episode_count":len(result),"episodes":result}


def rank(x):
    idx=sorted(range(len(x)),key=lambda i:x[i]);out=[0.0]*len(x);i=0
    while i<len(idx):
        j=i+1
        while j<len(idx) and x[idx[j]]==x[idx[i]]:j+=1
        rank_mean=(i+1+j)/2
        for k in idx[i:j]:out[k]=rank_mean
        i=j
    return out


def corr(pairs):
    if len(pairs)<2:return {"n":len(pairs),"pearson_r":None,"spearman_rho":None}
    x,y=zip(*pairs)
    if len(set(x))<2 or len(set(y))<2:return {"n":len(pairs),"pearson_r":None,"spearman_rho":None}
    return {"n":len(pairs),"pearson_r":st.correlation(x,y),"spearman_rho":st.correlation(rank(x),rank(y))}


def associations(rows, days, rid):
    if rid=="sys":return []
    out=[]
    for variable in ("afluencia_m3s","defluencia_m3s"):
        for lag in FLOW_LAGS:
            pairs=[]
            for d in days:
                prev=rows.get(d-D1)
                lagged=rows.get(d-timedelta(days=lag))
                current=rows[d]["volume_hm3"]
                if prev and lagged and all(x is not None for x in (current,prev["volume_hm3"],lagged[variable])):
                    pairs.append((lagged[variable],current-prev["volume_hm3"]))
            out.append({"variable":variable,"lag_days":lag,"response":"delta_volume_hm3_day_D_minus_D1",**corr(pairs)})
    return out


def run(root):
    by,dates,digest=load(root)
    result={"status":"observed_sar_only","source":"ANA/SAR — Sistema Cantareira, frozen Gold, 2018–2026","source_sha256":digest,
            "start":dates[0].isoformat(),"end":dates[-1].isoformat(),"observations_rows":sum(len(x) for x in by.values()),
            "notes":["Estatísticas retrospectivas da série inteira; médias diárias, nunca soma temporal de estoque.",
                     "DJF/MAM/JJA/SON são estações meteorológicas de calendário do hemisfério Sul, não precipitação medida.",
                     "P10 por série é referência descritiva de menor disponibilidade, não autorização/alerta oficial.",
                     "Correlações locais entre vazões e variação de volume são descritivas, sem inferir causalidade nem balanço hídrico.",
                     "Meteorologia não admitida; sem correlação chuva-volume nem período seco/chuvoso baseado em chuva medido."],
            "reservoirs":{}}
    for rid in IDS:
        series=by[rid]; name=series[dates[-1]]["reservoir"]
        cap={r["capacity_hm3"] for r in series.values()}
        if len(cap)!=1:raise ValueError("Unexpected varying capacity")
        monthly=[{"month":m,**stats_for(series,[d for d in dates if d.month==m])} for m in range(1,13)]
        seasons=[{"season":s,**stats_for(series,[d for d in dates if season(d.month)==s])} for s in SEASONS]
        last=series[dates[-1]]
        out={"reservoir_id":rid,"capacity_hm3":next(iter(cap)),"data_kind":last["data_kind"],
             "summary":stats_for(series,dates),"monthly":monthly,"seasons":seasons,
             "latest":{"date":dates[-1].isoformat(),"pct":last["volume_pct"],"hm3":last["volume_hm3"],"changes":changes(series,dates[-1])},
             "low_reference":low_periods(series,dates),"flow_associations":associations(series,dates,rid)}
        result["reservoirs"][name]=out
    assert sha(root/"data/gold/observations.csv")==digest
    return result


def write_exports(result,out):
    out.mkdir(parents=True,exist_ok=True)
    # Build every new artifact in a temporary location, then replace only our own exports.
    with tempfile.TemporaryDirectory(dir=out,prefix="eda-build-") as td:
        temp=Path(td)
        (temp/"eda.json").write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
        period=[];episodes=[];change=[];flow=[];reservoir=[]
        for name,r in result["reservoirs"].items():
            rid=r["reservoir_id"]
            prefix={"reservoir_id":rid,"reservoir":name}
            reservoir.append({**prefix,"capacity_hm3":r["capacity_hm3"],"data_kind":r["data_kind"],"threshold_p10_pct":r["low_reference"]["threshold_pct"],
                              "low_days":r["low_reference"]["n_days"],"latest_date":r["latest"]["date"],"latest_pct":r["latest"]["pct"],"latest_hm3":r["latest"]["hm3"],**r["summary"]})
            for key,kind in (("monthly","month"),("seasons","season")):
                period.extend({**prefix,"period_kind":kind,"period":str(row[kind]),**{k:v for k,v in row.items() if k!=kind}} for row in r[key])
            episodes.extend({**prefix,**e} for e in r["low_reference"]["episodes"])
            change.extend({**prefix,"date":r["latest"]["date"],**x} for x in r["latest"]["changes"])
            flow.extend({**prefix,**x} for x in r["flow_associations"])
        tables={"reservoir_summary":reservoir,"period_summary":period,"low_episode":episodes,"snapshot_change":change,"flow_correlation":flow}
        for table, rows in tables.items():
            with (temp/f"{table}.csv").open("w",encoding="utf-8",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=list(rows[0]))
                writer.writeheader();writer.writerows(rows)
        con=sqlite3.connect(temp/"eda.sqlite")
        try:
            con.execute("PRAGMA foreign_keys=ON")
            con.execute("CREATE TABLE manifest (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            con.executemany("INSERT INTO manifest VALUES (?,?)",[(k,str(result[k])) for k in ("source_sha256","start","end","status","observations_rows","source")])
            pk={"reservoir_summary":("reservoir_id",),"period_summary":("reservoir_id","period_kind","period"),"low_episode":("reservoir_id","start"),
                "snapshot_change":("reservoir_id","date","span"),"flow_correlation":("reservoir_id","variable","lag_days")}
            for table,rows in tables.items():
                keys=list(rows[0]);typ={k:next((type(row[k]) for row in rows if row[k] is not None),str) for k in keys}
                cols=[f'"{k}" '+("INTEGER" if typ[k] is int else "REAL" if typ[k] is float else "TEXT")+(" NOT NULL" if k in pk[table] else "") for k in keys]
                cols.append('PRIMARY KEY ('+','.join(f'"{c}"' for c in pk[table])+')')
                if table!="reservoir_summary":cols.append("FOREIGN KEY (reservoir_id) REFERENCES reservoir_summary(reservoir_id)")
                con.execute(f'CREATE TABLE "{table}" ('+",".join(cols)+")")
                con.executemany(f'INSERT INTO "{table}" VALUES ('+",".join("?" for _ in keys)+")",[[row[k] for k in keys] for row in rows])
            con.commit()
            if con.execute("PRAGMA integrity_check").fetchone()[0]!="ok" or con.execute("PRAGMA foreign_key_check").fetchall():
                raise ValueError("Analytical SQLite integrity failure")
        finally:con.close()
        for file in temp.iterdir():file.replace(out/file.name)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    out=args.output or args.root/"data/analytical_v14"
    result=run(args.root)
    write_exports(result,out)
    print("EDA reproducible: five SAR series, separate JSON, CSVs and SQLite; frozen Gold unchanged.")

if __name__=="__main__":main()
