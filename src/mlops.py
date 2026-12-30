"""AQUA NEXUS: documented fixed-time evaluation and operational local MLflow.

Run from project root: python -m src.mlops train
No data are imputed. Historical forecasts are labelled replay, and forecast
dates are historical relative to retrieval if latest source data are old.
"""
from __future__ import annotations
import argparse, hashlib, json, math, os
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import mlflow
import mlflow.sklearn
from mlflow.tracking import MlflowClient
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from src.ml_models import Persistence

MODEL_NAME="aqua-nexus-volume-7d"
EXPERIMENT="AQUA NEXUS — volume útil D+7"
HORIZON=7
SCOPE="Sistema Cantareira"
NUM=["current","lag7","lag14","lag28","delta7","delta28","month_sin","month_cos"]
FEATURES=["reservoir",*NUM]
THRESHOLD=.05
ROOT=Path(__file__).resolve().parents[1]

def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def iso(t):
    return pd.Timestamp(t).strftime("%Y-%m-%d")

def atomic_json(path, payload):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf8")
    tmp.replace(path)

def read_json(path, default=None):
    path=Path(path)
    return json.loads(path.read_text(encoding="utf8")) if path.is_file() else default

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def data_path(root):
    return Path(root)/"data/gold/observations.csv"

def output_path(root):
    return Path(root)/"data/gold/mlops.json"

def runtime_path(root):
    return Path(os.environ.get("AQUA_MLOPS_DIR",str(Path(root)/".runtime/mlops"))).resolve()

def data_quality(root):
    raw=pd.read_csv(data_path(root),usecols=["date","reservoir","volume_pct"],dtype={"reservoir":str})
    raw["date"]=pd.to_datetime(raw.date,format="%Y-%m-%d",errors="coerce")
    raw["volume_pct"]=pd.to_numeric(raw.volume_pct,errors="coerce")
    raw.loc[~np.isfinite(raw.volume_pct),"volume_pct"]=np.nan
    invalid_keys=raw[["date","reservoir"]].isna().any(axis=1)|raw.reservoir.fillna("").str.strip().eq("")
    dup=int(raw.loc[~invalid_keys].duplicated(["date","reservoir"],keep=False).sum())
    if dup or invalid_keys.any():
        raise ValueError(f"Chaves inválidas: {int(invalid_keys.sum())}, linhas em duplicidade: {dup}")
    q={"rows":len(raw),"missing_volume":int(raw.volume_pct.isna().sum()),"duplicate_keys":dup,"invalid_keys":int(invalid_keys.sum()),"reservoirs":int(raw.reservoir.nunique()),"start":iso(raw.date.min()),"end":iso(raw.date.max()),"missing_calendar_days":{}}
    for name,g in raw.groupby("reservoir"):
        q["missing_calendar_days"][name]=int((g.date.max()-g.date.min()).days+1-g.date.nunique())
    return raw.sort_values(["date","reservoir"]).reset_index(drop=True),q

def build_features(raw):
    """Exact calendar lookup for every lag and t+7, never shift by row count."""
    obs=raw[["date","reservoir","volume_pct"]].copy()
    x=obs.rename(columns={"volume_pct":"current"})
    for lag in (7,14,28):
        old=obs.rename(columns={"volume_pct":f"lag{lag}"}).copy()
        old["date"]+=pd.Timedelta(days=lag)
        x=x.merge(old,on=["date","reservoir"],how="left",validate="one_to_one")
    x["delta7"]=x.current-x.lag7
    x["delta28"]=x.current-x.lag28
    x["month_sin"]=np.sin(2*np.pi*x.date.dt.month/12)
    x["month_cos"]=np.cos(2*np.pi*x.date.dt.month/12)
    ahead=obs.rename(columns={"volume_pct":"actual_pct","date":"target"})
    x["target"]=x.date+pd.Timedelta(days=HORIZON)
    x=x.merge(ahead,on=["target","reservoir"],how="left",validate="one_to_one")
    return x.dropna(subset=FEATURES).sort_values(["date","reservoir"]).reset_index(drop=True)

def split(features):
    eligible=features.dropna(subset=["actual_pct"]).copy()
    if eligible.empty: raise ValueError("não há pares de observações separados por 7 dias")
    end=eligible.target.max()
    span=(end-eligible.date.min()).days
    width=min(365,max(90,int(span*.18)))
    dev_cut=end-pd.Timedelta(days=width)
    train_cut=dev_cut-pd.Timedelta(days=width)
    train=eligible[eligible.target<=train_cut].copy()
    dev=eligible[(eligible.date>train_cut)&(eligible.target<=dev_cut)].copy()
    test=eligible[eligible.date>dev_cut].copy()
    if min(train.date.nunique(),dev.date.nunique(),test.date.nunique())<30:
        raise ValueError("série insuficiente: cada partição requer ao menos 30 datas de origem")
    assert train.target.max()<dev.date.min()
    assert dev.target.max()<test.date.min()
    return train,dev,test

def make_estimator(name):
    if name=="persistencia": return Persistence()
    prep=ColumnTransformer([("id",OneHotEncoder(handle_unknown="ignore",sparse_output=False),["reservoir"]),("num",StandardScaler(),NUM)],remainder="drop")
    if name=="ridge": return make_pipeline(prep,Ridge(alpha=10.0))
    if name=="random_forest": return make_pipeline(prep,RandomForestRegressor(n_estimators=80,max_depth=9,min_samples_leaf=5,random_state=42,n_jobs=2))
    raise KeyError(name)

def scores(model,frame):
    p=model.predict(frame[FEATURES])
    actual=frame.actual_pct.to_numpy(float)
    return {"mae":float(mean_absolute_error(actual,p)),"rmse":float(root_mean_squared_error(actual,p)),"n":len(frame)}

def reference_distribution(train):
    result={}
    for name,g in train.groupby("reservoir"):
        values=g.current.to_numpy(float)
        result[name]=np.unique(np.quantile(values,np.linspace(0,1,11))[1:-1]).tolist()
    return {name:{"thresholds":bins,"proportions":hist(train.loc[train.reservoir==name,"current"],bins).tolist()} for name,bins in result.items()}

def hist(values,bins):
    # Infinite outer bins protect against out-of-range observations. Constant reference obtains two bins.
    counts=np.histogram(np.asarray(values),bins=[-np.inf,*bins,np.inf])[0].astype(float)
    return (counts+.5)/(counts.sum()+.5*len(counts))

def psi(values,ref):
    p=np.asarray(ref["proportions"])
    q=hist(values,ref["thresholds"])
    return float(np.sum((q-p)*np.log(q/p)))

def drift_history(frame,refs):
    out=[]
    frame=frame.assign(month=frame.date.dt.to_period("M"))
    for (month,name),g in frame.groupby(["month","reservoir"]):
        if name not in refs or g.date.nunique()<20: continue
        v=psi(g.current,refs[name])
        out.append({"window_start":iso(month.start_time),"window_end":iso(month.end_time),"reservoir":name,"psi":round(v,6),"status":"alto" if v>=.25 else ("atenção" if v>=.1 else "estável"),"n":len(g)})
    return out

def configure(root):
    runtime=runtime_path(root); runtime.mkdir(parents=True,exist_ok=True)
    artifacts=runtime/"artifacts"; artifacts.mkdir(exist_ok=True)
    uri=f"sqlite:///{runtime/'tracking.sqlite'}"
    mlflow.set_tracking_uri(uri); mlflow.set_registry_uri(uri)
    client=MlflowClient(tracking_uri=uri,registry_uri=uri)
    if not client.get_experiment_by_name(EXPERIMENT):
        client.create_experiment(EXPERIMENT,artifact_location=artifacts.as_uri())
    try: client.get_registered_model(MODEL_NAME)
    except mlflow.exceptions.MlflowException:
        client.create_registered_model(MODEL_NAME,description="Modelo educacional congelado de volume útil, sete dias")
    exp=client.get_experiment_by_name(EXPERIMENT).experiment_id
    return client,exp,runtime

def champion(client):
    try:return str(client.get_model_version_by_alias(MODEL_NAME,"champion").version)
    except mlflow.exceptions.MlflowException:return None

def version_info(client):
    active=champion(client)
    return [{"version":str(v.version),"model":v.tags.get("algorithm",v.version),"run_id":v.run_id,"status":v.tags.get("approval","candidate"),"alias":"champion" if str(v.version)==active else None,"created_at":datetime.fromtimestamp(v.creation_timestamp/1000,timezone.utc).isoformat()} for v in sorted(client.search_model_versions(f"name='{MODEL_NAME}'"),key=lambda v:int(v.version))]

def training_history(client,exp):
    out=[]
    for run in sorted(client.search_runs([exp]),key=lambda r:r.info.start_time):
        info=run.info; name=run.data.params.get("algorithm")
        for phase in ["development","holdout"]:
            metrics=run.data.metrics
            if f"{phase}_mae" not in metrics: continue
            out.append({"model":name,"run_id":info.run_id,"phase":phase,"started_at":datetime.fromtimestamp(info.start_time/1000,timezone.utc).isoformat(),"mae":float(metrics[f"{phase}_mae"]),"rmse":float(metrics[f"{phase}_rmse"]),"n":int(metrics[f"{phase}_n"]),"status":info.status})
    return out

def add_event(runtime,event,version,previous,reason):
    path=runtime/"events.json"
    data=read_json(path,[])
    data.append({"event":event,"version":str(version),"previous_version":str(previous) if previous else None,"reason":reason,"timestamp":utc()})
    atomic_json(path,data)
    return data

def load_version(client,version):
    v=client.get_model_version(MODEL_NAME,str(version))
    return mlflow.sklearn.load_model(v.source)

def register(client,exp,runtime,name,model,frame,metrics,hash_,ref,meta):
    with mlflow.start_run(experiment_id=exp,run_name=name) as run:
        mlflow.log_params({"algorithm":name,"horizon_days":HORIZON,"features":",".join(FEATURES),"dataset_sha256":hash_,"seed":42,**meta})
        mlflow.log_metrics({f"{item['phase']}_{key}":item[key] for item in metrics for key in ["mae","rmse","n"]})
        mlflow.log_dict(ref,"drift_reference.json")
        mlflow.log_dict(meta,"training_window.json")
        sample=frame[FEATURES].head(5)
        mlflow.sklearn.log_model(model,artifact_path="model",input_example=sample,pip_requirements=["mlflow==2.22.5","scikit-learn==1.8.0","pandas==2.2.3","numpy==2.3.5","cloudpickle==3.1.3"], code_paths=[str(Path(__file__).resolve().parent)])
        # register actual MLflow flavor, with source path resolved by registered run.
        run_id=run.info.run_id
        ver=mlflow.register_model(f"runs:/{run_id}/model",MODEL_NAME)
        version=str(ver.version)
        client.set_model_version_tag(MODEL_NAME,version,"algorithm",name)
        client.set_model_version_tag(MODEL_NAME,version,"approval","candidate")
        client.set_model_version_tag(MODEL_NAME,version,"dataset_sha256",hash_)
        client.set_model_version_tag(MODEL_NAME,version,"latest_observation",meta["data_end"])
        client.set_model_version_tag(MODEL_NAME,version,"fit_end",meta["fit_end"])
        client.set_model_version_tag(MODEL_NAME,version,"scope",meta["scope"])
        # independent reference per version for monitoring
        atomic_json(runtime/f"ref-{version}.json",ref)
        return version,run_id

def set_approval(client,runtime,version,status,reason):
    client.set_model_version_tag(MODEL_NAME,str(version),"approval",status)
    return add_event(runtime,"approve" if status=="approved" else "reject",version,champion(client),reason)

def activate(client,runtime,version,event,reason):
    info=client.get_model_version(MODEL_NAME,str(version))
    if info.tags.get("approval")!="approved":raise ValueError("Versão não aprovada")
    old=champion(client)
    # Actual MLflow Model Registry alias.
    client.set_registered_model_alias(MODEL_NAME,"champion",str(version))
    return add_event(runtime,event,version,old,reason)

def predict_rows(model,frame,version,kind):
    if frame.empty:return []
    vals=model.predict(frame[FEATURES])
    now=utc()
    return [{"reservoir":str(r.reservoir),"origin":iso(r.date),"target":iso(r.target),"forecast_pct":round(float(p),7),"actual_pct":round(float(r.actual_pct),7) if pd.notna(r.actual_pct) else None,"version":str(version),"logged_at":now,"kind":kind} for (_,r),p in zip(frame.iterrows(),vals)]

def error_history(rows):
    if not rows:return []
    df=pd.DataFrame(rows).dropna(subset=["actual_pct"])
    if df.empty:return []
    df["month"]=pd.to_datetime(df.target).dt.to_period("M")
    df["err"]=df.forecast_pct-df.actual_pct
    return [{"window_start":iso(month.start_time),"window_end":iso(month.end_time),"reservoir":name,"mae":round(float(g.err.abs().mean()),6),"rmse":round(float(np.sqrt((g.err**2).mean())),6),"n":len(g),"version":str(version)} for (month,name,version),g in df.groupby(["month","reservoir","version"])]

def merge_ledger(runtime,new_rows,raw=None):
    path=runtime/"prediction-log.json"
    prior=read_json(path,[])
    merged={(r["version"],r["kind"],r["reservoir"],r["origin"],r["target"]):r for r in prior}
    for row in new_rows:merged.setdefault((row["version"],row["kind"],row["reservoir"],row["origin"],row["target"]),row)
    if raw is not None:
        actual={(r.reservoir,iso(r.date)):float(r.volume_pct) for r in raw.itertuples() if pd.notna(r.volume_pct)}
        for r in merged.values():
            if r["actual_pct"] is None and (r["reservoir"],r["target"]) in actual:
                r["actual_pct"]=round(actual[(r["reservoir"],r["target"])],7)
                r["reconciled_at"]=utc()
    result=list(merged.values());atomic_json(path,result);return result

def train(root=ROOT):
    root=Path(root); raw_all,quality=data_quality(root); raw=raw_all[raw_all.reservoir==SCOPE].copy()
    if raw.empty: raise ValueError(f"Escopo primário ausente: {SCOPE}")
    features=build_features(raw); tr,dv,te=split(features)
    quality["model_data_end"]=iso(raw.date.max())
    hash_=digest(data_path(root)); runtime=runtime_path(root)
    client,exp,runtime=configure(root); old=champion(client)
    existing=read_json(output_path(root),{})
    if old and existing.get("dataset_sha256")==hash_ and existing.get("active_version")==old:
        return existing
    # Hyperparameter selection belongs ONLY to development. Exact candidate metrics are
    # measured on a frozen fit (train only) against dev AND holdout; no post-holdout refit.
    ref=reference_distribution(tr)
    meta={"train_origin_start":iso(tr.date.min()),"fit_end":iso(tr.target.max()),"development_origin_start":iso(dv.date.min()),"development_target_end":iso(dv.target.max()),"holdout_origin_start":iso(te.date.min()),"holdout_target_end":iso(te.target.max()),"data_end":quality["model_data_end"],"scope":SCOPE}
    metrics=[]; models={}; names=["persistencia","ridge","random_forest"]
    # Assess all model candidates strictly on development to choose one.
    for name in names:
        model=make_estimator(name); model.fit(tr[FEATURES],tr.actual_pct)
        models[name]=model
        metrics.append({"model":name,"phase":"development",**scores(model,dv)})
    dev={m["model"]:m for m in metrics}
    challenger=min(names[1:],key=lambda n:(dev[n]["mae"],n))
    # Only baseline and pre-selected challenger see final holdout.
    for name in ["persistencia",challenger]:
        metrics.append({"model":name,"phase":"holdout",**scores(models[name],te)})
    hold={m["model"]:m for m in metrics if m["phase"]=="holdout"}
    versions={}
    for name in names:
        rows=[m for m in metrics if m["model"]==name]
        version,runid=register(client,exp,runtime,name,models[name],tr,rows,hash_,ref,meta)
        versions[name]=version
    set_approval(client,runtime,versions["persistencia"],"approved","Baseline de referência validado, sem aprendizado.")
    if not old:activate(client,runtime,versions["persistencia"],"initialize","Champion inicial = persistência.")
    gate_dev=dev[challenger]["mae"]<=dev["persistencia"]["mae"]*(1-THRESHOLD)
    gate_test=hold[challenger]["mae"]<=hold["persistencia"]["mae"]
    valid_incumbent=True
    if old:
        old_obj=client.get_model_version(MODEL_NAME,old)
        old_end=pd.Timestamp(old_obj.tags.get("latest_observation","2100-01-01"))
        valid_incumbent=te.date.min()>old_end
        if valid_incumbent:
            incumbent=load_version(client,old)
            incumbent_score=scores(incumbent,te)["mae"]
            gate_test=gate_test and hold[challenger]["mae"]<incumbent_score
            # Only evaluate/potentially replace with baseline on a truly untouched test window.
            if not(gate_dev and gate_test) and hold["persistencia"]["mae"]<incumbent_score:
                activate(client,runtime,versions["persistencia"],"promote","Baseline superou incumbent em holdout novo e independente.")
    reason=f"Dev: redução MAE >= 5%? {gate_dev}; holdout não pior que baseline (e se aplicável, melhor que incumbent)? {gate_test}; holdout novo? {valid_incumbent}."
    if gate_dev and gate_test and valid_incumbent:
        set_approval(client,runtime,versions[challenger],"approved",reason)
        activate(client,runtime,versions[challenger],"promote",reason)
    else:
        set_approval(client,runtime,versions[challenger],"rejected",reason)
    for name in names[1:]:
        if name!=challenger:set_approval(client,runtime,versions[name],"rejected","Não selecionado em desenvolvimento; holdout não consultado.")
    active=champion(client); active_obj=client.get_model_version(MODEL_NAME,active)
    active_model=load_version(client,active)
    if active in versions.values():
        observations=te
    else:
        # Don't claim retrospective error independence when prior champion's training/evaluation
        # may overlap the current test. Replay only strictly new origins.
        observations=te[te.date>pd.Timestamp(active_obj.tags.get("latest_observation","2100-01-01"))]
    replay=predict_rows(active_model,observations,active,"historical_replay")
    # Forecast only latest date observed for each reservoir, and only if target unobserved.
    latest=features.loc[features.actual_pct.isna()].copy()
    last=raw.groupby("reservoir").date.max()
    latest=latest[latest.apply(lambda r:r.date==last[r.reservoir],axis=1)]
    forecast_rows=predict_rows(active_model,latest,active,"forecast")
    ledger=merge_ledger(runtime,replay+forecast_rows,raw)
    refs=read_json(runtime/f"ref-{active}.json",ref)
    drift=drift_history(features[features.date>pd.Timestamp(active_obj.tags["fit_end"])],refs)
    payload={"status":"executed_local","active_model":active_obj.tags.get("algorithm"),"active_version":active,"last_updated":utc(),"trained_at":utc(),"dataset_sha256":hash_,"quality":quality,"model_scope":SCOPE,"model_observations":len(raw),"windows":meta,"metrics":metrics,"baseline_metrics":[m for m in metrics if m["model"]=="persistencia"],"train_history":training_history(client,exp),"experiments":training_history(client,exp),"versions":version_info(client),"drift":drift,"errors":error_history([r for r in ledger if r["version"]==active and r["kind"]=="historical_replay"]),"forecast":[{"date":r["target"],"reservoir":r["reservoir"],"volume_pct":r["forecast_pct"],"origin":r["origin"],"version":r["version"]} for r in forecast_rows],"predictions":replay+forecast_rows,"promotions":read_json(runtime/"events.json",[]),"notes":["Execução local real de MLflow Tracking e Model Registry, não plataforma em produção.","Previsão pontual D+7 em % de volume útil; unidades de erro em pontos percentuais. Sem previsão intermediária ou garantia.","Previsões históricas são reprodução posterior, não emissão contemporânea ao período.","Escopo de ML exclusivo do Sistema Cantareira (agregado derivado de volumes oficiais); reservatórios individuais não entram no treino nem recebem previsão deste modelo.","Dados observados não imputados. Partições temporais com embargo de 7 dias. Modelos congelados após treino; seleção na validação, holdout usado uma vez para auditoria/promoção.","PSI deriva de distribuição do volume útil; mudança de estação/sazonalidade não prova degradação.","Champion exige no mínimo 5% de redução do MAE na validação; holdout não pior que baseline; eventual troca exige holdout novo e superar incumbent. Dados de teste não são usados para ajuste.","O gráfico de erros usa o champion, datas de destino observadas e replay histórico explicitamente identificado."]}
    atomic_json(output_path(root),payload)
    reconcile_external(root)
    payload=read_json(output_path(root))
    monitoring=monitor(root)
    payload["monitoring"]={k:v for k,v in monitoring.items() if k not in ("drift","quality")}
    atomic_json(output_path(root),payload)
    return payload

def reconcile_external(root=ROOT):
    """Independent, one-date observational check outside model selection/Gold.
    No dataset alteration or re-fit/promotion allowed here.
    """
    root=Path(root); path=root/"docs/dec7_external_check.json"
    evidence=read_json(path)
    payload=read_json(output_path(root))
    if not evidence or not payload:return None
    target=evidence["target_date"]
    if pd.Timestamp(target)<=pd.Timestamp(payload["windows"]["data_end"]):return None
    matching=[r for r in payload["predictions"] if r["kind"]=="forecast" and r["target"]==target and r["reservoir"]==SCOPE and r["version"]==payload["active_version"]]
    if len(matching)!=1:return None
    components=evidence["components"]
    assert {x["code"] for x in components}=={"29001","29002","29003","29004"} and len(components)==4
    assert all(x["http_status"]==200 and pd.to_datetime(x["row"]["date_raw"],format="%d/%m/%Y")==pd.Timestamp(target) for x in components)
    volume=sum(float(x["row"]["volume_hm3_raw"].replace(".","").replace(",",".")) for x in components)
    assert math.isclose(volume,evidence["system_volume_hm3"],abs_tol=1e-6)
    actual=100*volume/evidence["capacity_hm3"]
    assert math.isclose(actual,evidence["system_volume_pct"],abs_tol=1e-9)
    row=matching[0]; previous=payload.get("external_check",{})
    checked_at=previous.get("checked_at") or utc()
    record={"kind":"external_retrospective_spot_check","reservoir":SCOPE,"origin":row["origin"],"target":target,"version":row["version"],"forecast_pct":row["forecast_pct"],"actual_pct":actual,"absolute_error_pp":abs(row["forecast_pct"]-actual),"signed_error_pp":row["forecast_pct"]-actual,"source":"ANA/SAR, quatro fatos oficiais fora do corte; derivação por soma de hm³ / capacidade útil","retrieved_at":max(x["retrieved_at_utc"] for x in components),"checked_at":checked_at,"evidence_file":"docs/dec7_external_check.json","evidence_sha256":digest(path),"included_in_training":False,"included_in_holdout_metrics":False,"included_in_model_selection":False}
    row.update({"actual_pct":actual,"actual_source":"external_retrospective_spot_check","reconciled_at":checked_at})
    for forecast in payload["forecast"]:
        if forecast["date"]==target and forecast["reservoir"]==SCOPE:
            forecast.update({"actual_pct":actual,"absolute_error_pp":record["absolute_error_pp"],"actual_source":"external_retrospective_spot_check"})
    runtime=runtime_path(root); ledger_path=runtime/"prediction-log.json"
    ledger=read_json(ledger_path,[])
    for logged in ledger:
        if all(logged[k]==row[k] for k in ("version","kind","reservoir","origin","target")):
            logged.update({"actual_pct":actual,"actual_source":"external_retrospective_spot_check","reconciled_at":checked_at})
    atomic_json(ledger_path,ledger)
    payload["external_check"]=record
    note="Ponto de 07/12/2026 verificado externamente após o corte: comparação retrospectiva isolada, não integra Gold, treino, seleção, holdout principal ou promoção."
    if note not in payload["notes"]:payload["notes"].append(note)
    atomic_json(output_path(root),payload)
    return record

def monitor(root=ROOT):
    root=Path(root); raw_all,quality=data_quality(root); raw=raw_all[raw_all.reservoir==SCOPE].copy(); x=build_features(raw)
    client,_,runtime=configure(root)
    active=champion(client)
    if active is None:raise ValueError("Nenhum champion registrado; execute train.")
    v=client.get_model_version(MODEL_NAME,active)
    reference=read_json(runtime/f"ref-{active}.json")
    drift=drift_history(x[x.date>pd.Timestamp(v.tags["fit_end"])],reference)
    ledger=merge_ledger(runtime,[],raw)
    # Alert when consecutive full/latest eligible windows of SAME reservoir are high.
    alert=False
    for name in {r["reservoir"] for r in drift}:
        recent=[r for r in drift if r["reservoir"]==name][-2:]
        if len(recent)==2 and all(r["psi"]>=.25 for r in recent) and (pd.Period(recent[1]["window_start"],freq="M")-pd.Period(recent[0]["window_start"],freq="M")).n==1:alert=True
    if raw.empty: raise ValueError("Escopo primário ausente para monitoramento")
    quality["model_data_end"]=iso(raw.date.max())
    age=(pd.Timestamp(quality["model_data_end"])-pd.Timestamp(v.tags["latest_observation"])).days
    errors=error_history([r for r in ledger if r["kind"]=="forecast" and r["version"]==active])
    # Only new realized predictions, no replay error falsely treated as production evidence.
    enough_new=age>=365
    reason="drift em duas janelas consecutivas" if alert else "sem gatilho de drift em duas janelas"
    result={"champion":active,"quality":quality,"drift":drift,"realized_forecast_errors":errors,"new_calendar_days":age,"new_dataset":digest(data_path(root))!=v.tags["dataset_sha256"],"condition_met":bool(alert and enough_new and digest(data_path(root))!=v.tags["dataset_sha256"]),"reason":reason,"minimum_new_days":365}
    atomic_json(runtime/"monitor.json",result)
    return result

def conditional_retrain(root=ROOT):
    report=monitor(root)
    return train(root) if report["condition_met"] else report

def rollback(root,version):
    client,_,runtime=configure(root)
    target=client.get_model_version(MODEL_NAME,str(version))
    if target.tags.get("approval")!="approved":raise ValueError("Rollback somente para versão aprovada")
    prior=champion(client)
    if prior==str(version):raise ValueError("Versão já é champion")
    activate(client,runtime,str(version),"rollback","Rollback manual para versão previamente aprovada.")
    # Avoid stale dashboard claims about active model. API inference always uses actual registry alias.
    payload=read_json(output_path(root),{})
    if payload:
        payload.update({"active_version":str(version),"active_model":target.tags.get("algorithm"),"versions":version_info(client),"promotions":read_json(runtime/"events.json",[]),"last_updated":utc(),"status":"rollback_executed_local","forecast":[],"errors":[],"predictions":[],"drift":[]})
        payload.pop("external_check",None)
        payload.pop("monitoring",None)
        payload["notes"].append("Rollback realizado; indicadores de monitoramento e previsões da versão anterior foram removidos até nova execução.")
        atomic_json(output_path(root),payload)
    return {"active_version":champion(client),"previous_version":prior}

def main():
    p=argparse.ArgumentParser();p.add_argument("command",choices=["train","monitor","conditional-retrain","rollback","external-check"]);p.add_argument("--project",type=Path,default=ROOT);p.add_argument("--version")
    args=p.parse_args()
    if args.command=="train": result=train(args.project)
    elif args.command=="external-check": result=reconcile_external(args.project) or {"reason":"Sem ponto externo compatível com o snapshot"}
    elif args.command=="rollback":
        if not args.version:p.error("--version necessário")
        result=rollback(args.project,args.version)
    else:
        result=conditional_retrain(args.project) if args.command=="conditional-retrain" else monitor(args.project)
    print(json.dumps({k:result[k] for k in ["status","active_model","active_version","condition_met","reason","new_calendar_days","absolute_error_pp","actual_pct","forecast_pct"] if k in result},ensure_ascii=False))
if __name__=="__main__":main()
