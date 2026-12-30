"""Compile the offline HTML from immutable gold CSV and MLflow export."""
import csv,json,math,re
from pathlib import Path
D=Path(__file__).resolve().parent
ROOT=D.parent
gold=ROOT/'data'/'gold'
def number(s):
    try:
        f=float(s); return f if math.isfinite(f) else None
    except (ValueError, TypeError): return None
def read_json(path,default):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default
def build():
    source=gold/'observations.csv'
    if not source.exists(): raise FileNotFoundError('Execute primeiro o pipeline de dados: data/gold/observations.csv ausente')
    dates=set(); rows=[]
    with source.open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            row={k:r.get(k) for k in ('date','reservoir','reservoir_id','data_kind','snapshot_id','source_row')}
            for k in ('volume_pct','volume_hm3','cota_m','afluencia_m3s','defluencia_m3s','capacity_hm3'): row[k]=number(r.get(k))
            if not row['date'] or not row['reservoir']: raise ValueError('date/reservoir ausente')
            key=(row['date'],row['reservoir'])
            if key in dates: raise ValueError(f'Chave Gold duplicada: {key}')
            dates.add(key);rows.append(row)
    rows.sort(key=lambda r:(r['date'],r['reservoir']))
    if not rows: raise ValueError('Gold vazia')
    record={'observations':rows,'mlops':read_json(gold/'mlops.json',{'status':'not_exported','notes':['Exportação MLOps ainda indisponível. Nenhuma métrica simulada.']}),'metadata':read_json(gold/'metadata.json',{})}
    html=(D/'template.html').read_text()
    files={'/*CSS*/':D/'style.css','/*THREE*/':D/'vendor'/'three.min.js','/*PLOTLY*/':D/'vendor'/'plotly.min.js','/*APP*/':D/'app.js'}
    for token,path in files.items():
        val=path.read_text(encoding='utf-8')
        if path.suffix=='.js':val=re.sub(r'</script',r'<\\/script',val,flags=re.I)
        html=html.replace(token,val)
    html=html.replace('/*PAYLOAD*/',json.dumps(record,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<','\\u003c'))
    # Payload experimental separado: preserva integralmente o registro Gold + MLOps original.
    v14={
        'meteorology':read_json(ROOT/'data'/'analytical_v14'/'meteorology_gate.json',None),
        'eda':read_json(ROOT/'data'/'analytical_v14'/'eda.json',None),
        'candidates':read_json(ROOT/'data'/'experimental'/'v1.4'/'predictive_water.json',None),
    }
    html=html.replace('/*PAYLOAD_V14*/',json.dumps(v14,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<','\\u003c'))
    (D/'index.html').write_text(html,encoding='utf-8')
    print(f'Dashboard: dashboard/index.html ({len(rows):,} Gold rows)')
if __name__=='__main__':build()
