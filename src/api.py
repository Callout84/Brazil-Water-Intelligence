"""Local FastAPI application. Static GitHub Pages do not host this API."""
from pathlib import Path
import os
from datetime import date
from threading import Lock
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from src import mlops

class PredictionRequest(BaseModel):
    reservoir: str
    origin: date|None=None

class Prediction(BaseModel):
    reservoir: str
    origin: date
    target: date
    forecast_pct: float
    model: str
    version: str
    issued_at: str
    kind: str

def create_app(project: Path|None=None):
    project=Path(project or os.environ.get("AQUA_PROJECT_DIR",str(mlops.ROOT))).resolve()
    app=FastAPI(title="AQUA NEXUS — API local",version="1.0",description="Demonstração educacional histórica. Não é telemetria em tempo real nem alerta oficial.")
    def ready():
        if not mlops.data_path(project).is_file():
            raise HTTPException(503,detail="Base analítica ausente. Execute pipeline de dados primeiro.")
        if not (mlops.runtime_path(project)/"tracking.sqlite").exists():
            raise HTTPException(503,detail="Registro de modelos local ausente. Execute python -m src.mlops train.")
        cli,_,runtime=mlops.configure(project)
        version=mlops.champion(cli)
        if not version: raise HTTPException(503,detail="Champion não registrado.")
        return cli,version,runtime
    @app.get("/health")
    def health():
        try: _,version,_=ready()
        except HTTPException as err: return {"status":"unavailable","reason":err.detail,"mode":"local","live_telemetry":False}
        return {"status":"ready","mode":"local","active_version":version,"live_telemetry":False}
    @app.get("/mlops")
    def status():
        cli,version,_=ready()
        snap=mlops.read_json(mlops.output_path(project))
        if not snap or snap.get("active_version")!=version:raise HTTPException(503,detail="Snapshot não sincronizado com registro local.")
        return snap
    @app.get("/observations")
    def observations(reservoir:str,start:date|None=None,end:date|None=None,limit:int=Query(1000,ge=1,le=5000)):
        if not mlops.data_path(project).is_file():raise HTTPException(503,detail="Base ausente.")
        frame,_=mlops.data_quality(project)
        if reservoir not in frame.reservoir.unique():raise HTTPException(404,detail="Reservatório não encontrado.")
        if start and end and start>end:raise HTTPException(422,detail="O início não pode ser posterior ao fim.")
        frame=frame[frame.reservoir==reservoir]
        if start:frame=frame[frame.date>=str(start)]
        if end:frame=frame[frame.date<=str(end)]
        return {"observations":[{"date":mlops.iso(r.date),"reservoir":r.reservoir,"volume_pct":None if mlops.pd.isna(r.volume_pct) else float(r.volume_pct)} for r in frame.head(limit).itertuples()],"returned":min(limit,len(frame)),"total":len(frame),"unit":"% de volume útil"}
    ledger_lock=Lock()
    def predict_service(reservoir:str,origin:date|None=None,persist=False):
        cli,version,runtime=ready()
        model_version=cli.get_model_version(mlops.MODEL_NAME,version)
        raw,_=mlops.data_quality(project)
        obs=raw[raw.reservoir==reservoir]
        if obs.empty:raise HTTPException(404,detail="Reservatório não encontrado.")
        if reservoir!=model_version.tags.get("scope"):raise HTTPException(422,detail="Modelo experimental disponível exclusivamente para o Sistema Cantareira.")
        requested=mlops.pd.Timestamp(origin) if origin else obs.date.max()
        if requested<=mlops.pd.Timestamp(model_version.tags["fit_end"]):
            raise HTTPException(422,detail="Origem anterior ao término do treino; risco de vazamento.")
        features=mlops.build_features(raw)
        row=features[(features.reservoir==reservoir)&(features.date==requested)]
        if row.empty:raise HTTPException(422,detail="Origem ou lags calendários necessários ausentes; nenhuma imputação.")
        model=mlops.load_version(cli,version)
        prediction=mlops.predict_rows(model,row,version,"api_replay" if mlops.pd.notna(row.iloc[0].actual_pct) else "forecast")[0]
        if persist:
            # POST registers the result idempotently at the persistent version/date key.
            # GET is intentionally a preview. API and CLI writes should not run concurrently.
            with ledger_lock:
                ledger=mlops.merge_ledger(runtime,[prediction],raw)
                prediction=next(r for r in ledger if all(r[k]==prediction[k] for k in ["reservoir","version","origin","target","kind"]))
        return {"reservoir":reservoir,"origin":prediction["origin"],"target":prediction["target"],"forecast_pct":prediction["forecast_pct"],"model":model_version.tags.get("algorithm"),"version":version,"issued_at":prediction["logged_at"],"kind":prediction["kind"]}
    @app.get("/predict",response_model=Prediction)
    def preview(reservoir:str,origin:date|None=None):
        """Read-only preview using the active registered version."""
        return predict_service(reservoir,origin,persist=False)
    @app.post("/predict",response_model=Prediction)
    def issue(req:PredictionRequest):
        """Register prediction/replay with timestamp + version in local ledger."""
        return predict_service(req.reservoir,req.origin,persist=True)
    return app

app=create_app()
