"""Independent synthetic fixtures for QA only. Never exposed as observed dashboard data."""
import json
import shutil
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from src import mlops
from src.api import create_app

def raw(days=800):
    return pd.DataFrame({"date":pd.date_range("2018-01-01",periods=days),"reservoir":"Sistema Cantareira","volume_pct":np.arange(days)*.07+5})

def test_exact_lags_and_target_gap():
    df=raw(70); x=mlops.build_features(df)
    assert x.iloc[0].date==df.date.iloc[28]
    r=x[x.date==df.date.iloc[40]].iloc[0]
    assert np.isclose(r.lag28,df.volume_pct.iloc[12])
    assert np.isclose(r.actual_pct,df.volume_pct.iloc[47])
    broken=df[df.date!=df.date.iloc[47]]
    x2=mlops.build_features(broken)
    assert np.isnan(x2[x2.date==df.date.iloc[40]].iloc[0].actual_pct)
    assert not (x2.date==df.date.iloc[54]).any() # lag 7 missing, no row shift

def test_future_no_leakage():
    df=raw(); cutoff=df.date.iloc[500]
    x=mlops.build_features(df)
    changed=df.copy(); changed.loc[df.date>cutoff,"volume_pct"]+=1000
    y=mlops.build_features(changed)
    cols=["date",*mlops.FEATURES]
    pd.testing.assert_frame_equal(x.loc[x.date<=cutoff,cols],y.loc[y.date<=cutoff,cols])
    tr,dv,te=mlops.split(x)
    assert tr.target.max()<dv.date.min()
    assert dv.target.max()<te.date.min()
    assert all((te.target-te.date).dt.days==7)

def test_insufficient_samples():
    with pytest.raises(ValueError): mlops.split(mlops.build_features(raw(45)))

def test_psi_and_baseline():
    data=np.arange(100)
    ref={"thresholds":[25,50,75],"proportions":mlops.hist(data,[25,50,75]).tolist()}
    assert mlops.psi(data,ref)==pytest.approx(0)
    assert mlops.psi(data+200,ref)>0.25
    x=mlops.build_features(raw(60)).dropna(subset=["actual_pct"])
    model=mlops.Persistence().fit(x[mlops.FEATURES],x.actual_pct)
    assert mlops.scores(model,x)["mae"]==pytest.approx(.49)
    assert mlops.scores(model,x)["rmse"]==pytest.approx(.49)

def test_duplicate_key_fails(tmp_path):
    target=tmp_path/"data/gold";target.mkdir(parents=True)
    d=raw(50);pd.concat([d,d.iloc[[1]]]).to_csv(target/"observations.csv",index=False)
    with pytest.raises(ValueError,match="duplicidade"):mlops.data_quality(tmp_path)

def test_ledger_reconcile_and_keep_timestamp(tmp_path):
    r={"reservoir":"R","origin":"2020-01-01","target":"2020-01-08","forecast_pct":12.0,"actual_pct":None,"version":"1","logged_at":"historical fixture","kind":"forecast"}
    rows=mlops.merge_ledger(tmp_path,[r])
    assert rows[0]["actual_pct"] is None
    obs=pd.DataFrame({"reservoir":["R"],"date":[pd.Timestamp("2020-01-08")],"volume_pct":[10.0]})
    rows=mlops.merge_ledger(tmp_path,[],obs)
    assert rows[0]["actual_pct"]==10.0 and rows[0]["logged_at"]=="historical fixture"
    assert mlops.error_history(rows)[0]["mae"]==2

@pytest.fixture(scope="module")
def trained(tmp_path_factory):
    root=tmp_path_factory.mktemp("mlflow_e2e")
    path=root/"data/gold";path.mkdir(parents=True)
    raw().to_csv(path/"observations.csv",index=False)
    payload=mlops.train(root)
    return root,payload

def test_tracking_register_and_reproducible_replay(trained):
    root,report=trained;cli,exp,runtime=mlops.configure(root)
    assert report["status"]=="executed_local"
    assert len(cli.search_runs([exp]))==3
    assert len(cli.search_model_versions(f"name='{mlops.MODEL_NAME}'"))==3
    assert report["active_version"]==mlops.champion(cli)
    # Two metrics on chosen holdout (baseline and selected challenger); no multiple testing.
    assert len([r for r in report["metrics"] if r["phase"]=="holdout"])==2
    assert all(r["mae"]>=0 and r["rmse"]>=r["mae"]-1e-8 for r in report["metrics"])
    assert report["dataset_sha256"]==mlops.digest(mlops.data_path(root))
    assert mlops.train(root)["last_updated"]==report["last_updated"] # checkpoint, no duplicate models
    assert len(cli.search_runs([exp]))==3
    for r in report["forecast"]:
        assert (pd.Timestamp(r["date"])-pd.Timestamp(r["origin"])).days==7

def test_registry_can_reject_then_approve_and_rollback_in_isolated_fixture(trained):
    root,report=trained;cli,exp,runtime=mlops.configure(root)
    initial=mlops.champion(cli)
    rejected=next(v["version"] for v in report["versions"] if v["status"]=="rejected")
    with pytest.raises(ValueError):mlops.activate(cli,runtime,rejected,"promote","QA reject")
    approved_others=[v for v in report["versions"] if v["status"]=="approved" and v["version"]!=initial]
    assert approved_others, "The deterministic synthetic fixture must yield two legitimately approved versions"
    alternate=approved_others[0]["version"]
    mlops.activate(cli,runtime,alternate,"promote","QA promotion")
    assert mlops.champion(cli)==alternate
    result=mlops.rollback(root,initial)
    assert result["active_version"]==initial and mlops.champion(cli)==initial
    assert mlops.read_json(runtime/"events.json")[-1]["event"]=="rollback"
    assert mlops.read_json(mlops.output_path(root))["forecast"]==[]

def test_monitor_no_new_records_no_retraining(trained):
    root,_=trained
    report=mlops.monitor(root)
    assert report["condition_met"] is False
    assert report["new_calendar_days"]==0
    assert not report["new_dataset"]

def test_api_contracts(trained):
    root,report=trained
    cli=TestClient(create_app(root))
    health=cli.get("/health").json()
    assert health["status"]=="ready" and health["live_telemetry"] is False
    assert cli.get("/mlops").status_code==200
    obs=cli.get("/observations",params={"reservoir":"Sistema Cantareira","limit":3})
    assert obs.status_code==200 and obs.json()["returned"]==3
    assert cli.get("/observations",params={"reservoir":"UNKNOWN"}).status_code==404
    assert cli.get("/predict",params={"reservoir":"UNKNOWN"}).status_code==404
    result=cli.get("/predict",params={"reservoir":"Sistema Cantareira"})
    assert result.status_code==200,result.text
    body=result.json()
    assert body["kind"]=="forecast"
    assert (pd.Timestamp(body["target"])-pd.Timestamp(body["origin"])).days==7
    assert body["version"]==health["active_version"]
    first=cli.post("/predict",json={"reservoir":"Sistema Cantareira"}).json()
    second=cli.post("/predict",json={"reservoir":"Sistema Cantareira"}).json()
    assert first["issued_at"]==second["issued_at"] and first["version"]==body["version"]
    assert cli.get("/predict",params={"reservoir":"Sistema Cantareira","origin":"2018-01-01"}).status_code==422

def test_unavailable_api(tmp_path):
    api=TestClient(create_app(tmp_path))
    assert api.get("/health").json()["status"]=="unavailable"
    assert api.get("/mlops").status_code==503
    assert api.get("/predict",params={"reservoir":"x"}).status_code==503


def test_conditional_retrain_on_new_unseen_year(trained):
    root,report=trained
    old_hash=report["dataset_sha256"]
    # Deterministic isolated fixture only: one extra year of rising levels triggers high PSI.
    raw(1180).to_csv(mlops.data_path(root),index=False)
    monitor=mlops.monitor(root)
    assert monitor["condition_met"] is True
    assert monitor["new_calendar_days"]>=365 and monitor["new_dataset"]
    assert len(monitor["realized_forecast_errors"])>=1
    outcome=mlops.conditional_retrain(root)
    assert outcome["dataset_sha256"]!=old_hash
    assert len(outcome["versions"])==6
    assert len({r["run_id"] for r in outcome["train_history"]})==6

def test_published_snapshot_real_metrics_reconcile():
    root=mlops.ROOT
    if not mlops.data_path(root).is_file() or not mlops.output_path(root).is_file():
        pytest.skip("Snapshot de projeto ausente: execute o pipeline.")
    report=mlops.read_json(mlops.output_path(root))
    raw,_=mlops.data_quality(root)
    system=raw[raw.reservoir==mlops.SCOPE].set_index("date").volume_pct
    replay=[r for r in report["predictions"] if r["kind"]=="historical_replay"]
    assert len(replay)>300
    assert all(r["reservoir"]==mlops.SCOPE and r["version"]==report["active_version"] for r in replay)
    for row in replay:
        assert (pd.Timestamp(row["target"])-pd.Timestamp(row["origin"])).days==7
        assert row["actual_pct"]==pytest.approx(system.loc[pd.Timestamp(row["target"])],abs=1e-7)
    err=np.array([r["forecast_pct"]-r["actual_pct"] for r in replay])
    metric=next(r for r in report["metrics"] if r["model"]==report["active_model"] and r["phase"]=="holdout")
    assert np.abs(err).mean()==pytest.approx(metric["mae"],abs=1e-7)
    assert np.sqrt(np.mean(err**2))==pytest.approx(metric["rmse"],abs=1e-7)
    assert report["dataset_sha256"]==mlops.digest(mlops.data_path(root))


def test_external_point_keeps_holdout_independent():
    root=mlops.ROOT
    if not (root/"docs/dec7_external_check.json").is_file() or not mlops.output_path(root).is_file():
        pytest.skip("Ponto externo opcional ausente.")
    report=mlops.read_json(mlops.output_path(root))
    ext=report["external_check"]
    assert ext["kind"]=="external_retrospective_spot_check"
    assert not (ext["included_in_training"] or ext["included_in_holdout_metrics"] or ext["included_in_model_selection"])
    assert pd.Timestamp(ext["target"])>pd.Timestamp(report["windows"]["data_end"])
    assert ext["actual_pct"]==pytest.approx(100*634.48/981.56)
    assert ext["absolute_error_pp"]==pytest.approx(abs(ext["forecast_pct"]-ext["actual_pct"]))
    assert ext["evidence_sha256"]==mlops.digest(root/ext["evidence_file"])
    assert max(r["window_end"] for r in report["errors"])<ext["target"]
    assert all(r["kind"]!="historical_replay" or r["target"]!=ext["target"] for r in report["predictions"])
