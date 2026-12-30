"""Aqua Nexus | ANA SAR factual daily data; deterministic Bronze→Gold build."""
from __future__ import annotations
import argparse, csv, datetime as dt, gzip, hashlib, html, json, pathlib, re, sqlite3, urllib.request, urllib.parse, unicodedata
import pandas as pd
import numpy as np

ROOT=pathlib.Path(__file__).resolve().parents[1]
DATA=ROOT/'data'
BASE='https://www.ana.gov.br/sar0/MedicaoCantareira'
RESOLUTION='https://www.gov.br/ana/pt-br/legislacao/resolucoes/resolucoes-regulatorias/2017/925/'
CAPACITY_SOURCE='https://www.gov.br/ana/pt-br/acesso-a-informacao/legislacao2/resolucoes/resolucoes-regulatorias/2017/Anexo925a.jpg'
START,END='2018-01-01','2026-11-30'
RESERVOIRS={
 '29001':('Jaguari-Jacareí',808.04,820.80,844.00),
 '29002':('Cachoeira',69.65,811.72,821.88),
 '29003':('Atibainha',96.26,781.88,786.72),
 '29004':('Paiva Castro',7.61,743.80,745.61)
}
JOBS=[(code,START,END) for code in ('29001','29002','29004')]+[
 ('29003',START,'2025-12-31'),('29003','2026-01-01',END)]
BRONZE_FIELDS=['reservoir_id_raw','reservoir_raw','cota_raw','volume_hm3_raw',
               'volume_pct_raw','afluencia_raw','defluencia_raw','date_raw','source_row']
NUM_FIELDS={'cota_raw':'cota_m','volume_hm3_raw':'volume_hm3','volume_pct_raw':'volume_pct',
            'afluencia_raw':'afluencia_m3s','defluencia_raw':'defluencia_m3s'}

def digest(data: bytes)->str:
    return hashlib.sha256(data).hexdigest()

def source_url(code,start,end):
    f=lambda d:dt.date.fromisoformat(d).strftime('%d/%m/%Y')
    return BASE+'?'+urllib.parse.urlencode(dict(dropDownListReservatorios=code,dataInicial=f(start),dataFinal=f(end)))

def filename(code,start,end):
    return f'{code}_{start}_{end}'

def parse_html(data: bytes):
    # Explicit class markers verified in actual SAR historical table; reject structural change.
    s=data.decode('utf-8')
    records=[]
    for row in re.findall(r'<tr>\s*((?:<td class="text-center coluna_[1-8]">.*?</td>\s*){8})</tr>',s,re.S):
        cells=[html.unescape(re.sub('<[^>]*>','',cell)).strip() for cell in re.findall(r'<td[^>]+>(.*?)</td>',row,re.S)]
        if len(cells)!=8: raise ValueError('SAR table schema changed')
        records.append(dict(zip(BRONZE_FIELDS,[*cells,len(records)+1])))
    markers=s.count('text-center coluna_8')
    if not records or markers!=len(records): raise ValueError(f'SAR extraction mismatch markers={markers}, records={len(records)}')
    return records

def write_json(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8')

def prepare_bronze(data_dir=DATA, refresh=False, use_cached_html=True):
    bdir=data_dir/'bronze'; bdir.mkdir(parents=True,exist_ok=True)
    metadata=bdir/'manifest.json'
    previous={m['snapshot_id']:m for m in json.loads(metadata.read_text())['snapshots']} if metadata.exists() else {}
    snapshots=[]
    for code,start,end in JOBS:
        sid=filename(code,start,end)
        html_path=bdir/(sid+'.html.gz'); csv_path=bdir/(sid+'.csv')
        url=source_url(code,start,end)
        if not refresh and csv_path.exists() and sid in previous:
            entry=previous[sid]
            if digest(csv_path.read_bytes())!=entry['csv_sha256']: raise ValueError(f'{csv_path.name} hash mismatch')
            snapshots.append(entry); continue
        if use_cached_html and not refresh and html_path.exists():
            data=gzip.decompress(html_path.read_bytes())
            fetched=dt.datetime.fromtimestamp(html_path.stat().st_mtime,dt.timezone.utc).isoformat()
            status=None
        else:
            # No private credentials and no hidden APIs; documented public GET form.
            with urllib.request.urlopen(url,timeout=120) as response:
                status=response.status
                if status!=200: raise RuntimeError(f'SAR HTTP {status}')
                data=response.read()
            fetched=dt.datetime.now(dt.timezone.utc).isoformat()
        records=parse_html(data)
        if any(r['reservoir_id_raw']!=code for r in records): raise ValueError('unexpected reservoir code')
        # Store original factual values only, without copying site HTML into the redistributable package.
        # Preserve cached raw HTML privately and validate fresh result before replacing cache.
        if refresh or not html_path.exists():
            html_path.write_bytes(gzip.compress(data,mtime=0))
        with csv_path.open('w',encoding='utf-8',newline='') as f:
            writer=csv.DictWriter(f,BRONZE_FIELDS,lineterminator='\n')
            writer.writeheader(); writer.writerows(records)
        snapshots.append(dict(snapshot_id=sid,reservoir_id=code,requested_start=start,requested_end=end,
            source_url=url,retrieved_at_utc=fetched,http_status_observed=status,raw_sha256=digest(data),
            csv_sha256=digest(csv_path.read_bytes()),raw_bytes=len(data),raw_rows=len(records),
            source_csv=csv_path.name,raw_html_private=html_path.name))
    write_json(metadata,dict(source=BASE,snapshots=snapshots,attribution='ANA — Sistema de Acompanhamento de Reservatórios (SAR), Sistema Cantareira',format='factual table fields (strings), extracted from official public HTML; HTML retained only privately'))
    return snapshots

def norm_name(s):
    return unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().casefold().strip()

def clean_snapshots(data_dir=DATA):
    manifests=json.loads((data_dir/'bronze/manifest.json').read_text())['snapshots']
    sources=[]; out_of_range=[]; invalid=[]
    for m in manifests:
        path=data_dir/'bronze'/m['source_csv']
        if digest(path.read_bytes())!=m['csv_sha256']: raise ValueError('source hash mismatch '+path.name)
        df=pd.read_csv(path,dtype=str,keep_default_na=False)
        if list(df.columns)!=BRONZE_FIELDS: raise ValueError('unexpected Bronze columns')
        df['snapshot_id']=m['snapshot_id']; df['source_row']=df.source_row.astype(int)
        df['date']=pd.to_datetime(df.date_raw,format='%d/%m/%Y',errors='coerce').dt.strftime('%Y-%m-%d')
        df['reservoir_id']=df.reservoir_id_raw
        df['reservoir']=df.reservoir_id.map(lambda x:RESERVOIRS.get(x,('',))[0])
        if (df.reservoir_id!=m['reservoir_id']).any() or (df.reservoir.map(norm_name)!=df.reservoir_raw.map(norm_name)).any():
            raise ValueError('unrecognized source ID/name')
        for old,new in NUM_FIELDS.items():
            # Decimal comma; thousands separator dot only if comma present.
            values=df[old].str.strip().map(lambda x:x.replace('.','').replace(',','.') if ',' in x else x)
            df[new]=pd.to_numeric(values,errors='coerce')
            bad=df[new].isna() & ~df[old].str.strip().isin(['','-','—','ND','N/D'])
            if bad.any(): invalid.extend(df.loc[bad,['snapshot_id','source_row',old]].to_dict('records'))
        if df.date.isna().any(): raise ValueError('invalid dates')
        mask=(df.date<m['requested_start'])|(df.date>m['requested_end'])
        out_of_range.extend(df.loc[mask,['snapshot_id','source_row','date','reservoir_id']].to_dict('records'))
        sources.append(df.loc[~mask,['date','reservoir','reservoir_id','volume_pct','volume_hm3','cota_m','afluencia_m3s','defluencia_m3s','snapshot_id','source_row']])
    if invalid: raise ValueError(f'unexpected numeric source values: {invalid[:5]}')
    raw=pd.concat(sources,ignore_index=True)
    key=['date','reservoir_id']; dups=raw.duplicated(key,keep=False)
    if dups.any():
        dup_groups=raw[dups].groupby(key,dropna=False)[['volume_pct','volume_hm3','cota_m','afluencia_m3s','defluencia_m3s']].nunique(dropna=False)
        if (dup_groups>1).any().any(): raise ValueError('conflicting duplicate fact keys')
    duplicate_count=int(raw.duplicated(key).sum())
    clean=raw.drop_duplicates(key).sort_values(key).reset_index(drop=True)
    if any((clean[k].dropna()<0).any() for k in ['volume_hm3','afluencia_m3s','defluencia_m3s']): raise ValueError('negative storage or flows; investigate source')
    clean['capacity_hm3']=clean.reservoir_id.map(lambda x:RESERVOIRS[x][1])
    expected_pct=100*clean.volume_hm3/clean.capacity_hm3
    # Input values independently reported with 2 decimals; permit summed rounding envelope.
    pct_diff=(clean.volume_pct-expected_pct).abs()
    max_rounding=0.005000001 + 100*0.005000001/clean.capacity_hm3
    # Historical curve/rounding revisions may cause small deviations; flag, do not silently replace observations.
    nonreconciled=clean.loc[pct_diff>max_rounding,['date','reservoir_id','volume_pct','volume_hm3','capacity_hm3']].copy()
    nonreconciled['absolute_pct_diff']=pct_diff[pct_diff>max_rounding]
    expected=pd.date_range(START,END).strftime('%Y-%m-%d')
    gaps={}
    for code in RESERVOIRS:
        actual=set(clean.loc[(clean.reservoir_id==code)&clean.volume_pct.notna(),'date'])
        gaps[code]=[date for date in expected if date not in actual]
    audit=dict(source_rows=sum(m['raw_rows'] for m in manifests),excluded_out_of_range=len(out_of_range),
        out_of_range_rows=out_of_range,duplicate_rows_removed=duplicate_count,silver_rows=len(clean),
        missing_volume_dates_by_reservoir=gaps,null_counts={k:int(clean[k].isna().sum()) for k in NUM_FIELDS.values()},
        volume_pct_min=float(clean.volume_pct.min()),volume_pct_max=float(clean.volume_pct.max()),
        max_abs_reported_vs_hm3_pct_diff=float(pct_diff.max()),
        capacity_reconciliation_flag_count=len(nonreconciled),
        capacity_reconciliation_flags=nonreconciled.to_dict('records'))
    return clean,manifests,audit

def scalar(x):
    if pd.isna(x): return None
    return x.item() if isinstance(x,np.generic) else x

def rows(df,columns):
    return [tuple(scalar(x) for x in row) for row in df[columns].itertuples(index=False,name=None)]

def build(data_dir=DATA):
    clean,manifests,audit=clean_snapshots(data_dir)
    sdir=data_dir/'silver'; gdir=data_dir/'gold'
    sdir.mkdir(parents=True,exist_ok=True); gdir.mkdir(parents=True,exist_ok=True)
    clean.to_csv(sdir/'observations.csv',index=False,float_format='%.8f',lineterminator='\n')
    clean.to_parquet(sdir/'observations.parquet',index=False)
    db=gdir/'water.sqlite'
    temp=db.with_suffix('.tmp')
    temp.unlink(missing_ok=True)
    with sqlite3.connect(temp) as con:
        con.executescript((ROOT/'sql/water_schema.sql').read_text())
        con.executemany('INSERT INTO dim_reservoir VALUES (?,?,?,?,?)',[(code,*r) for code,r in RESERVOIRS.items()])
        con.executemany('INSERT INTO dim_calendar VALUES (?)',[(d,) for d in pd.date_range(START,END).strftime('%Y-%m-%d')])
        fields=['snapshot_id','reservoir_id','requested_start','requested_end','source_url','retrieved_at_utc','raw_sha256','csv_sha256','raw_rows']
        con.executemany('INSERT INTO source_snapshots VALUES (?,?,?,?,?,?,?,?,?)',[tuple(m[k] for k in fields) for m in manifests])
        fields=['date','reservoir_id','volume_pct','volume_hm3','cota_m','afluencia_m3s','defluencia_m3s','snapshot_id','source_row']
        con.executemany('INSERT INTO fact_observations VALUES (?,?,?,?,?,?,?,?,?)',rows(clean,fields))
        gold=pd.read_sql_query('SELECT * FROM v_gold_observations ORDER BY date,reservoir_id',con)
        monthly=pd.read_sql_query('SELECT * FROM v_monthly ORDER BY month,reservoir_id',con)
        assert con.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert not con.execute('PRAGMA foreign_key_check').fetchall()
    temp.replace(db)
    gold.to_csv(gdir/'observations.csv',index=False,float_format='%.8f',lineterminator='\n')
    gold.to_parquet(gdir/'observations.parquet',index=False)
    monthly.to_csv(gdir/'monthly.csv',index=False,float_format='%.8f',lineterminator='\n')
    monthly.to_parquet(gdir/'monthly.parquet',index=False)
    audit['gold_rows']=len(gold); audit['derived_system_rows']=int((gold.reservoir_id=='sys').sum())
    audit['system_dates_missing']=[d for d in pd.date_range(START,END).strftime('%Y-%m-%d') if d not in set(gold.loc[gold.reservoir_id=='sys','date'])]
    write_json(gdir/'audit.json',audit)
    meta=dict(title='Brasil Water Intelligence — Aqua Nexus',source=BASE,source_name='ANA SAR — Dados de operação dos reservatórios Cantareira',
              start=START,end=END,granularity='daily',volume_unit='percent of useful operating capacity',data_kind='observed and derived_observed',
              resolution=RESOLUTION,capacity_reference=CAPACITY_SOURCE,reservoirs=[dict(reservoir_id=code,reservoir=r[0],capacity_hm3=r[1],cota_min_m=r[2],cota_max_m=r[3]) for code,r in RESERVOIRS.items()]+[dict(reservoir_id='sys',reservoir='Sistema Cantareira',capacity_hm3=981.56)],
              system_capacity_hm3=981.56,system_formula='100 * sum(observed useful volume in hm3 of all four reservoirs that day)/981.56; missing if incomplete',
              source_warning='Dados históricos brutos sujeitos à revisão pelo SAR. Não é telemetria em tempo real. Defluência é liberação a jusante; não contém transferências por túneis.',
              source_license='Dados públicos abertos: SAR consta como base aberta e disponível em dados.gov.br no Plano de Dados Abertos ANA 2025–2027, linha 64. Atribuir ANA/SAR. HTML e elementos visuais originais não redistribuídos.',
              observed_rows=int(len(clean)),system_rows=audit['derived_system_rows'],rows=len(gold),
              snapshots=[{k:m[k] for k in ['snapshot_id','retrieved_at_utc','source_url','raw_sha256','csv_sha256']} for m in manifests],
              observations_sha256=digest((gdir/'observations.csv').read_bytes()))
    write_json(gdir/'metadata.json',meta)
    print(f'Gold: {len(gold)} lines; observed {len(clean)}; system {audit["derived_system_rows"]}; coverage {START}–{END}')
    return gold,audit

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['fetch','build','all'])
    parser.add_argument('--refresh',action='store_true',help='Fetch current source snapshots again (may revise historic records).')
    parser.add_argument('--data-dir',type=pathlib.Path,default=DATA)
    args=parser.parse_args()
    if args.command in ('fetch','all'): prepare_bronze(args.data_dir,args.refresh)
    if args.command in ('build','all'): build(args.data_dir)
if __name__=='__main__': main()
