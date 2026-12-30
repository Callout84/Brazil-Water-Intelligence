"""Build separate SQL/CSV/Excel exports from frozen v1.4 experimental result JSONs."""
from pathlib import Path
import csv, hashlib, json, sqlite3, tempfile, shutil
from contextlib import closing
from datetime import datetime
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
A=ROOT/'data/analytical_v14'
P=ROOT/'data/experimental/v1.4'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows_from(data):
    series=data['series']
    out={name:[] for name in ('candidate_metrics','candidate_intervals','candidate_interval_season','candidate_predictions','candidate_monthly','candidate_next_forecast','candidate_promotion','candidate_windows')}
    for x in series:
        r=x['reservoir'];scope=x['scope'];base={'reservoir':r,'scope':scope}
        for m in x['metrics']:out['candidate_metrics'].append({**base,**m})
        for v in x['intervals']:
            out['candidate_intervals'].append({**base,**{k:v.get(k) for k in ('method','nominal_coverage','status','calibration_n','conformal_rank','coverage','width_mean','n','covered_n','met_empirical_nominal','approved_for_forecast')},'calibration_offsets_pp':json.dumps(v.get('calibration_offsets_pp'))})
            for m in v['by_season']:out['candidate_interval_season'].append({**base,'method':v['method'],**m})
        for m in x['holdout_predictions']:out['candidate_predictions'].append({**base,**m,'status':'historical_experimental_only'})
        for m in x['monthly_backtest']:out['candidate_monthly'].append({**base,**m})
        out['candidate_next_forecast'].append({**base,'selected_model':x['selected_model'],**x['next_forecast']})
        g=x['promotion'];out['candidate_promotion'].append({**base,'eligible':g['eligible'],'criteria_json':json.dumps(g['criteria'],ensure_ascii=False),'reasons_json':json.dumps(g['reasons'],ensure_ascii=False)})
        for phase,m in x['windows'].items():out['candidate_windows'].append({**base,'phase':phase,**m})
    return out
def export():
    gold=ROOT/'data/gold/water.sqlite';before=sha(gold)
    candidates=json.loads((P/'predictive_water.json').read_text())
    meteo=json.loads((A/'meteorology_gate.json').read_text())
    assert candidates['status']=='experimental_only' and not any(s['promotion']['eligible'] for s in candidates['series'])
    collections=rows_from(candidates)
    collections['weather_gate']=[{'status':meteo['status'],'admitted_station_count':meteo['admitted_station_count'],'forecast_use':meteo['forecast_use'],'series_json':json.dumps(meteo['available_series'],ensure_ascii=False),'reasons_json':json.dumps(meteo['reasons'],ensure_ascii=False)}]
    db=A/'intelligence_v14.sqlite';xlsx=A/'AQUA_NEXUS_analytical_v14.xlsx'
    with tempfile.TemporaryDirectory(prefix='aqua14-export-',dir=A) as temp:
        tmp=Path(temp);tmpdb=tmp/'intelligence_v14.sqlite'
        with closing(sqlite3.connect(f'file:{A/"eda.sqlite"}?mode=ro',uri=True)) as src, closing(sqlite3.connect(tmpdb)) as dest:
            src.backup(dest)
            for name,rows in collections.items():
                pd.DataFrame(rows).to_sql(name,dest,index=False,if_exists='fail')
            dest.executescript('''
            CREATE INDEX idx_candidate_metrics_scope_phase ON candidate_metrics(reservoir,phase,model);
            CREATE INDEX idx_candidate_prediction_target ON candidate_predictions(reservoir,target);
            CREATE VIEW v_candidate_holdout AS SELECT reservoir,scope,model,n,mae,rmse,bias FROM candidate_metrics WHERE phase='holdout';
            CREATE VIEW v_interval_summary AS SELECT reservoir,method,nominal_coverage,coverage,width_mean,approved_for_forecast FROM candidate_intervals;
            ''')
            assert dest.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
            assert dest.execute('PRAGMA foreign_key_check').fetchall()==[]
            dest.commit()
            tables=[x[0] for x in dest.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
            # New workbook and CSV are additive analytical exports. No credentials or external data.
            with pd.ExcelWriter(tmp/'AQUA_NEXUS_analytical_v14.xlsx',engine='openpyxl') as writer:
                for t in tables:
                    df=pd.read_sql_query(f'SELECT * FROM "{t}"',dest)
                    df.to_excel(writer,sheet_name=t[:31],index=False)
                    ws=writer.book[t[:31]];ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
                writer.book.properties.title='AQUA NEXUS — diagnósticos experimentais v1.4'
                writer.book.properties.creator='Hewerson Francelino — projeto educacional'
            for name,rows in collections.items():
                pd.DataFrame(rows).to_csv(tmp/f'{name}.csv',index=False,encoding='utf-8')
        shutil.copy2(tmpdb,db)
        shutil.copy2(tmp/'AQUA_NEXUS_analytical_v14.xlsx',xlsx)
        for name in collections:shutil.copy2(tmp/f'{name}.csv',A/f'{name}.csv')
    assert sha(gold)==before
    result={'status':'exported_separate','frozen_water_sqlite_sha256':before,'sqlite_sha256':sha(db),'excel_sha256':sha(xlsx),'tables':{k:len(v) for k,v in collections.items()},'candidate_status':'experimental_only','weather_gate':meteo['status']}
    (A/'export_manifest.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':export()
