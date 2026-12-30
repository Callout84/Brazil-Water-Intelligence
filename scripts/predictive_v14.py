"""Reproducible, offline D+7 candidate study. Never writes Gold or champion registry."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys
import warnings

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src import mlops as base

SCOPES=('Jaguari-Jacareí','Cachoeira','Atibainha','Paiva Castro','Sistema Cantareira')
MODEL_NAMES=('persistencia','ridge','random_forest')
HORIZON=7
NOMINAL=.90
SEED=42
WIDTH=365
FROZEN_END='2026-11-30'
MIN_PHASE=90
ARTIFACT=ROOT/'data/experimental/v1.4/predictive_water.json'
REGISTRY_AUDIT=ARTIFACT.with_name('registry_audit.json')
NAMESPACE='aqua-nexus-v14-experimental'

def iso(value): return pd.Timestamp(value).strftime('%Y-%m-%d')
def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def rounded(value): return round(float(value),8)
def atom(path,payload):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
    temp.replace(path)

def validate_observations(raw):
    required={'date','reservoir','volume_pct','volume_hm3','capacity_hm3'}
    if not required.issubset(raw): raise ValueError('Colunas ANA obrigatórias ausentes')
    f=raw.copy()
    f['date']=pd.to_datetime(f.date,format='%Y-%m-%d',errors='coerce')
    if f.date.isna().any() or f.reservoir.isna().any() or f.duplicated(['date','reservoir']).any():
        raise ValueError('Chaves ANA inválidas ou duplicadas')
    if set(f.reservoir)!=set(SCOPES): raise ValueError('Escopos ANA incompletos ou inesperados')
    for field in ['volume_pct','volume_hm3','capacity_hm3']:
        f[field]=pd.to_numeric(f[field],errors='coerce')
        if f[field].isna().any() or not np.isfinite(f[field]).all():
            raise ValueError(f'{field}: ausências/inválidos bloqueiam este experimento; sem imputação')
    if not f.volume_pct.between(0,100).all() or not (f.volume_hm3>=0).all() or not (f.capacity_hm3>0).all():
        raise ValueError('Valores físicos incompatíveis com o estudo')
    capacities=f.groupby('reservoir').capacity_hm3
    if not capacities.nunique().eq(1).all(): raise ValueError('Capacidade variável: exige revisão metodológica')
    by_series=f.groupby('reservoir').date.agg(['min','max','nunique'])
    gaps={name:int((row['max']-row['min']).days+1-row['nunique']) for name,row in by_series.iterrows()}
    same_span=by_series['min'].nunique()==1 and by_series['max'].nunique()==1
    if any(gaps.values()) or not same_span: raise ValueError('Datas incompletas entre séries: não preencher observações')
    indiv=f[f.reservoir!='Sistema Cantareira'].groupby('date')[['volume_hm3','capacity_hm3']].sum()
    system=f[f.reservoir=='Sistema Cantareira'].set_index('date').sort_index()
    if not indiv.index.equals(system.index): raise ValueError('Datas agregadas não conciliadas')
    reconciliation=(indiv.volume_hm3/indiv.capacity_hm3*100-system.volume_pct).abs()
    if not np.allclose(indiv.volume_hm3,system.volume_hm3,rtol=0,atol=1e-7) or not np.allclose(indiv.capacity_hm3,system.capacity_hm3,rtol=0,atol=1e-7) or reconciliation.max()>1e-7:
        raise ValueError('Volume agregado ou capacidade não conciliado; nunca somar percentuais')
    return f.sort_values(['date','reservoir']).reset_index(drop=True),{
        'status':'passed','rows':len(f),'missing_calendar_days':gaps,'duplicate_keys':0,
        'invalid_values':0,'aggregate_reconciliation_max_abs_pp':rounded(reconciliation.max()),
        'capacity_hm3':{name:float(value) for name,value in capacities.first().items()}
    }

def partition(features, end):
    """Fixed D+7 targets, four disjoint origin/target periods; 7 origins embargo."""
    end=pd.Timestamp(end)
    hold_start=end-pd.Timedelta(days=WIDTH)
    cal_start=hold_start-pd.Timedelta(days=WIDTH)
    dev_start=cal_start-pd.Timedelta(days=WIDTH)
    x=features.loc[features.actual_pct.notna()].copy()
    out={
      'train':x.loc[x.target<=dev_start],
      'development':x.loc[(x.date>dev_start)&(x.target<=cal_start)],
      'calibration':x.loc[(x.date>cal_start)&(x.target<=hold_start)],
      'holdout':x.loc[(x.date>hold_start)&(x.target<=end)]
    }
    if min(len(i) for i in out.values())<MIN_PHASE: raise ValueError('Partições são insuficientes para o protocolo congelado')
    for left,right in zip(out,list(out)[1:]):
        if (out[right].date.min()-out[left].target.max()).days<=0: raise ValueError('Sobreposição temporal')
        if (out[right].date.min()-out[left].date.max()).days<=HORIZON: raise ValueError('Embargo inferior ao horizonte')
    return out

def describe(frame):
    return {'origin_start':iso(frame.date.min()),'origin_end':iso(frame.date.max()),
            'target_start':iso(frame.target.min()),'target_end':iso(frame.target.max()),'n':len(frame)}

def predict(model,frame):
    y=np.asarray(model.predict(frame[base.FEATURES]),dtype=float)
    if not np.isfinite(y).all(): raise ValueError('Previsões não finitas')
    return y

def errors(actual,forecast):
    a=np.asarray(actual,dtype=float);p=np.asarray(forecast,dtype=float)
    return {'mae':rounded(mean_absolute_error(a,p)), 'rmse':rounded(root_mean_squared_error(a,p)),
            'bias':rounded(np.mean(p-a)), 'n':int(len(a)), 'out_of_bounds_n':int(((p<0)|(p>100)).sum())}

def season(month):
    return 'Verão (DJF)' if month in (12,1,2) else 'Outono (MAM)' if month in (3,4,5) else 'Inverno (JJA)' if month in (6,7,8) else 'Primavera (SON)'

def interval_offsets(actual,forecast,nominal=NOMINAL):
    """Calibration-set residual quantiles and finite-sample rank score, never test data."""
    residual=np.asarray(actual,dtype=float)-np.asarray(forecast,dtype=float)
    if len(residual)<MIN_PHASE or not np.isfinite(residual).all(): raise ValueError('Calibração insuficiente')
    alpha=1-nominal
    low,high=np.quantile(residual,[alpha/2,1-alpha/2],method='linear')
    rank=math.ceil((len(residual)+1)*nominal)
    if rank>len(residual): raise ValueError('Não há quantil conformal finito')
    radius=float(np.sort(np.abs(residual))[rank-1])
    return {'residual_quantile':(float(low),float(high)),'temporal_split_conformal':(-radius,radius)},rank

def bounds(p,offset):
    # Enforce physically feasible volume percentages; same clipping applied to all
    # evaluated bands and documented (raw point predictions are NOT modified).
    return np.clip(np.asarray(p)+offset[0],0,100),np.clip(np.asarray(p)+offset[1],0,100)

def interval_score(actual,lo,hi,mask=None):
    a,l,h=np.asarray(actual),np.asarray(lo),np.asarray(hi)
    if mask is not None: a,l,h=a[mask],l[mask],h[mask]
    if len(a)==0:return {'coverage':None,'width_mean':None,'n':0,'covered_n':0}
    covered=(l<=a)&(a<=h)
    return {'coverage':rounded(covered.mean()),'width_mean':rounded(np.mean(h-l)),'n':int(len(a)),'covered_n':int(covered.sum())}

def one_series(frame,scope,end,quality,champion,source_hash):
    phases=partition(frame,end)
    tr,dv,cal,hold=(phases[k] for k in ('train','development','calibration','holdout'))
    models={};metrics=[];dev_raw={}
    def evaluate(name,phase,model,df):
        p=predict(model,df); values=errors(df.actual_pct,p)
        metrics.append({'model':name,'phase':phase,**values})
        return p
    for name in MODEL_NAMES:
        est=base.make_estimator(name)
        est.fit(tr[base.FEATURES],tr.actual_pct)
        models[name]=est
        predictions=evaluate(name,'development',est,dv)
        dev_raw[name]=float(mean_absolute_error(dv.actual_pct,predictions))
    selected=min(MODEL_NAMES,key=lambda n:(dev_raw[n],MODEL_NAMES.index(n)))
    cal_pred=evaluate(selected,'calibration',models[selected],cal)
    hold_pred=evaluate(selected,'holdout',models[selected],hold)
    baseline_pred=hold_pred if selected=='persistencia' else evaluate('persistencia','holdout',models['persistencia'],hold)
    offsets,rank=interval_offsets(cal.actual_pct,cal_pred)
    refs=base.reference_distribution(tr)
    drift=base.drift_history(pd.concat([dv,cal,hold],ignore_index=True),refs)
    drift=[{k:v for k,v in row.items() if k!='reservoir'} for row in drift]
    drift_month={row['window_start'][:7]:row['status'] for row in drift}
    target_season=np.array([season(m) for m in hold.target.dt.month])
    origin_drift=np.array([drift_month.get(iso(d)[:7],'sem_psi') for d in hold.date])
    interval_results=[];series_bounds={}
    for name,offset in offsets.items():
        low,high=bounds(hold_pred,offset);series_bounds[name]=(low,high)
        score=interval_score(hold.actual_pct,low,high)
        interval_results.append({'method':name,'nominal_coverage':NOMINAL,'status':'historical_experimental_only',
            'calibration_n':len(cal),'calibration_offsets_pp':[rounded(x) for x in offset],
            'conformal_rank':rank if name=='temporal_split_conformal' else None,
            **score,'by_season':[{'season':se,**interval_score(hold.actual_pct,low,high,target_season==se)} for se in ('Verão (DJF)','Outono (MAM)','Inverno (JJA)','Primavera (SON)')],
            'by_drift':[{'group':g,**interval_score(hold.actual_pct,low,high,origin_drift==g)} for g in ('estável','atenção','alto','sem_psi')],
            'met_empirical_nominal':score['coverage']>=NOMINAL,
            'approved_for_forecast':False})
    residual_l,residual_h=series_bounds['residual_quantile'];conformal_l,conformal_h=series_bounds['temporal_split_conformal']
    predictions=[]
    for i,(_,r) in enumerate(hold.iterrows()):
        predictions.append({'origin':iso(r.date),'target':iso(r.target),'actual_pct':rounded(r.actual_pct),
          'forecast_pct':rounded(hold_pred[i]),'baseline_pct':rounded(baseline_pred[i]),
          'residual_low':rounded(residual_l[i]),'residual_high':rounded(residual_h[i]),
          'conformal_low':rounded(conformal_l[i]),'conformal_high':rounded(conformal_h[i])})
    monthly=[]
    for month,idx in hold.groupby(hold.target.dt.to_period('M')).indices.items():
        ix=np.asarray(idx);monthly.append({'period':str(month),**errors(hold.actual_pct.to_numpy()[ix],hold_pred[ix]),'baseline_mae':errors(hold.actual_pct.to_numpy()[ix],baseline_pred[ix])['mae']})
    last=frame.loc[frame.date==pd.Timestamp(end)]
    next_forecast=None
    if len(last)==1:
        p=float(predict(models[selected],last)[0])
        if 0<=p<=100:
            next_forecast={'origin':iso(last.date.iloc[0]),'target':iso(last.target.iloc[0]),'forecast_pct':rounded(p),
               'derived_hm3':rounded(p*quality['capacity_hm3'][scope]/100),'status':'experimental_only'}
    baseline_m=next(m for m in metrics if m['model']=='persistencia' and m['phase']=='holdout')
    selected_m=next(m for m in metrics if m['model']==selected and m['phase']=='holdout')
    historical_improvement=None if dev_raw['persistencia']==0 else 100*(dev_raw['persistencia']-dev_raw[selected])/dev_raw['persistencia']
    prior_end=pd.Timestamp(champion['windows']['data_end'])
    criteria={
      'data_quality_passed':quality['status']=='passed',
      'new_dataset':source_hash!=champion['dataset_sha256'],
      'new_calendar_days':(pd.Timestamp(end)-prior_end).days,
      'minimum_new_days':365,
      'independent_holdout':bool(hold.date.min()>prior_end),
      'dev_mae_improves_baseline_5pct':bool(historical_improvement is not None and historical_improvement>=5),
      'holdout_not_worse_baseline':selected_m['mae']<=baseline_m['mae'],
      'beats_incumbent_on_new_holdout':None,
      'human_approval':False}
    eligible,reasons=promotion_policy(criteria)
    result={'reservoir':scope,'scope':'aggregate_separate' if scope=='Sistema Cantareira' else 'reservoir_individual',
          'capacity_hm3':quality['capacity_hm3'][scope],'selected_model':selected,
          'windows':{k:describe(v) for k,v in phases.items()},'metrics':metrics,
          'intervals':interval_results,'holdout_predictions':predictions,'monthly_backtest':monthly,
          'next_forecast':next_forecast,'promotion':{'eligible':eligible,'criteria':criteria,'reasons':reasons,
             'dev_mae_improvement_pct':None if historical_improvement is None else rounded(historical_improvement)},
          'drift':drift}
    return result,models

def promotion_policy(criteria):
    """Conservative review gate only; never writes an alias or performs promotion."""
    conditions={
      'data_quality_passed':'Validação dos dados não aprovada.',
      'new_dataset':'SHA dos dados inalterado em relação ao champion.',
      'independent_holdout':'Holdout não é posterior à última observação conhecida; evidência não independente.',
      'dev_mae_improves_baseline_5pct':'Redução do MAE em desenvolvimento inferior a 5% ou não verificável.',
      'holdout_not_worse_baseline':'Holdout pior que persistência ou não verificável.',
      'beats_incumbent_on_new_holdout':'Não há evidência de superioridade ao incumbent em holdout novo.',
      'human_approval':'Não há autorização humana explícita para promoção.'}
    reasons=[msg for key,msg in conditions.items() if criteria.get(key) is not True]
    age=criteria.get('new_calendar_days')
    if not isinstance(age,(int,float)) or age<criteria.get('minimum_new_days',365):
        reasons.append('Menos de 365 dias adicionais desde a versão ativa.')
    return not reasons,reasons

def compute(root=ROOT):
    root=Path(root)
    source=root/'data/gold/observations.csv'
    snapshot_path=root/'data/gold/mlops.json'
    champion=json.loads(snapshot_path.read_text(encoding='utf8'))
    if champion.get('active_model')!='ridge' or str(champion.get('active_version'))!='2':
        raise ValueError('Champion congelado não é Ridge v2; revisão humana necessária')
    source_hash=digest(source);old_snapshot_hash=digest(snapshot_path)
    raw,quality=validate_observations(pd.read_csv(source,usecols=['date','reservoir','volume_pct','volume_hm3','capacity_hm3']))
    end=iso(raw.date.max())
    if end!=FROZEN_END: raise ValueError('Corte diferente do protocolo v1.4. Pré-registre e revise o protocolo antes de avaliar novos dados.')
    features=base.build_features(raw)
    results=[]; models={}
    for scope in SCOPES:
        row,objects=one_series(features.loc[features.reservoir==scope].copy(),scope,end,quality,champion,source_hash)
        results.append(row);models[scope]=objects
    # Independent experiment predictions are not a simultaneous reconciled forecast.
    # This diagnostic computes a capacity-weighted comparison, never a sum of %s.
    forecasts={r['reservoir']:r['next_forecast'] for r in results}
    reconciliation=None
    if all(forecasts.values()):
        weighted=sum(forecasts[n]['derived_hm3'] for n in SCOPES[:-1])/quality['capacity_hm3']['Sistema Cantareira']*100
        direct=forecasts['Sistema Cantareira']['forecast_pct']
        reconciliation={'weighted_individual_pct':rounded(weighted),'direct_system_pct':direct,
          'difference_pp':rounded(direct-weighted),'status':'diagnostic_only_not_hierarchically_reconciled'}
    payload={'schema_version':'1.4.0','status':'experimental_only','horizon_days':7,'dataset_sha256':source_hash,
       'champion_snapshot_sha256':old_snapshot_hash,'data_end':end,'champion_protected':{'model':'ridge','version':'2'},
       'quality':quality,'protocol':{'seed':SEED,'phase_width_days':WIDTH,'calibration_nominal_coverage':NOMINAL,
            'features':base.FEATURES,'selection':'development MAE only, frozen fit; persistence tie preference',
            'embargo_days':HORIZON,'holdout_independence_for_promotion':False,'meteorology_used':False,
            'model_parameters':{'persistencia':{'learning':False},'ridge':{'alpha':10.0},
               'random_forest':{'n_estimators':80,'max_depth':9,'min_samples_leaf':5,'random_state':42,'n_jobs':2}}},
       'notes':['Previsão experimental D+7, reprodução histórica; não é monitoramento atual.',
         'Holdout 2026 do agregado já consultado; não é teste independente para promoção. Séries individuais permanecem candidatas.',
         'Calibração temporal separada, origens e alvos sem sobreposição; resíduos dependentes, sem garantia de cobertura.',
         'Bandas apenas para avaliação histórica; não homologadas para prever novas datas.',
         'D+15/D+30 não avaliados: foco D+7 e ausência de janela temporal nova suficiente para aprovação.',
         'Sem meteorologia; somente observações SAR disponíveis na origem. Não há arquivo de versões históricas de revisões intradiárias.',
         'O candidato agregado é independente dos quatro individuais; a divergência ponderada não é reconciliada, não combinar previsões.'],
       'cross_series':reconciliation,'series':results,'registry':{'status':'separate_audit','file':'registry_audit.json','champion_modified':False}}
    if source_hash!=digest(source) or old_snapshot_hash!=digest(snapshot_path):raise RuntimeError('Snapshot de entrada modificado')
    return payload,models,features

def register_candidates(payload,models,features,runtime):
    """Real isolated MLflow runs; selected candidates only are registered, no alias."""
    import mlflow
    import mlflow.sklearn
    from mlflow.tracking import MlflowClient
    runtime=Path(runtime).resolve()
    # No implicit use of the legacy runtime. Do not append duplicate registrations.
    if runtime.name!='v14-candidates' or runtime.exists() and any(runtime.iterdir()):
        raise ValueError('Use diretório isolado vazio chamado v14-candidates; não reutilize runtime anterior.')
    runtime.mkdir(parents=True,exist_ok=True)
    artifacts=runtime/'artifacts';artifacts.mkdir()
    tracking=f'sqlite:///{runtime/"tracking.sqlite"}'
    old_tracking,old_registry=mlflow.get_tracking_uri(),mlflow.get_registry_uri()
    runs=[];versions=[]
    try:
        mlflow.set_tracking_uri(tracking);mlflow.set_registry_uri(tracking)
        client=MlflowClient(tracking_uri=tracking,registry_uri=tracking)
        experiment=client.create_experiment('AQUA NEXUS v1.4 experimental D+7',artifact_location=artifacts.as_uri())
        for i,row in enumerate(payload['series']):
            scope=row['reservoir'];selected=row['selected_model']
            for algorithm,model in models[scope].items():
                with mlflow.start_run(experiment_id=experiment,run_name=f'{scope} | {algorithm}') as run:
                    mlflow.log_params({'algorithm':algorithm,'scope':scope,'dataset_sha256':payload['dataset_sha256'],
                      'horizon_days':7,'features':','.join(payload['protocol']['features']),'seed':SEED,'selected':algorithm==selected,
                      **payload['protocol']['model_parameters'][algorithm]})
                    mlflow.log_dict(row['windows'],'windows.json')
                    mlflow.log_metrics({f"{m['phase']}_{k}":m[k] for m in row['metrics'] if m['model']==algorithm for k in ('mae','rmse','bias','n','out_of_bounds_n')})
                    mlflow.set_tags({'evaluation':'historical_experimental','promotion':'blocked','champion_protected':'ridge_v2'})
                    run_id=run.info.run_id
                    if algorithm==selected:
                        # The selected candidate artifact is a loadable native sklearn flavor.
                        train=partition(features.loc[features.reservoir==scope],payload['data_end'])['train']
                        mlflow.sklearn.log_model(model,artifact_path='model',input_example=train[base.FEATURES].head(3),
                            pip_requirements=['mlflow==2.22.5','scikit-learn==1.8.0','pandas==2.2.3','numpy==2.3.5','cloudpickle==3.1.3'],
                            code_paths=[str(ROOT/'src')])
                        name=f'{NAMESPACE}-{i+1}'
                        ver=mlflow.register_model(f'runs:/{run_id}/model',name)
                        version=str(ver.version)
                        client.set_model_version_tag(name,version,'approval','experimental_pending')
                        client.set_model_version_tag(name,version,'scope',scope)
                        client.set_model_version_tag(name,version,'dataset_sha256',payload['dataset_sha256'])
                        actual=client.get_model_version(name,version)
                        if actual.aliases: raise RuntimeError('Alias inesperado no registro experimental')
                        loaded=mlflow.sklearn.load_model(actual.source)
                        probe=train[base.FEATURES].head(3)
                        if not np.array_equal(np.asarray(loaded.predict(probe)),np.asarray(model.predict(probe))):
                            raise ValueError('Artefato candidato não reproduz previsão da sonda.')
                        versions.append({'name':name,'version':version,'scope':scope,'algorithm':algorithm,'run_id':run_id,'approval':'experimental_pending','aliases':[],'load_probe_verified':True})
                info=client.get_run(run_id)
                runs.append({'run_id':run_id,'scope':scope,'algorithm':algorithm,'status':info.info.status,
                   'selected':algorithm==selected,'started_utc':datetime.fromtimestamp(info.info.start_time/1000,timezone.utc).isoformat()})
        if len(runs)!=15 or len(versions)!=5: raise RuntimeError('Registro experimental incompleto')
        return {'status':'executed_local_isolated','dataset_sha256':payload['dataset_sha256'],'runtime_distributed':False,
             'champion_modified':False,'registered_model_count':len(versions),'run_count':len(runs),
             'runs':runs,'versions':versions,'events':[],'promotion_status':'blocked','operational_alias':'not_created'}
    finally:
        mlflow.set_tracking_uri(old_tracking);mlflow.set_registry_uri(old_registry)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ARTIFACT)
    parser.add_argument('--registry-dir',type=Path)
    parser.add_argument('--registry-audit',type=Path,default=REGISTRY_AUDIT)
    args=parser.parse_args()
    # Restrict output to distinct paths; never write legacy Gold or runtime.
    protected=(ROOT/'data/gold').resolve()
    targets=[args.output.resolve()]
    if args.registry_dir: targets.extend([args.registry_dir.resolve(),args.registry_audit.resolve()])
    if any(x==protected or protected in x.parents for x in targets) or len(set(targets))!=len(targets):
        raise ValueError('Caminho protegido ou repetido')
    payload,models,features=compute()
    if args.registry_dir:
        audit=register_candidates(payload,models,features,args.registry_dir)
        atom(args.registry_audit,audit)
    atom(args.output,payload)
    print(json.dumps({'output':str(args.output),'series':len(payload['series']),'dataset_sha256':payload['dataset_sha256'],
       'registry_audit':str(args.registry_audit) if args.registry_dir else None,'champion_modified':False},ensure_ascii=False))

if __name__=='__main__':main()
