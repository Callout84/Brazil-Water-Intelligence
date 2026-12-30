"""Independent implementation: compare every factual Bronze value and system total."""
from pathlib import Path
from datetime import datetime
from decimal import Decimal
from html import unescape
import csv, gzip, hashlib, json, re, sqlite3
import pandas as pd
import pytest
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data'; G=DATA/'gold'; B=DATA/'bronze'
D=Decimal
fields={'volume_pct':'volume_pct_raw','volume_hm3':'volume_hm3_raw','cota_m':'cota_raw','afluencia_m3s':'afluencia_raw','defluencia_m3s':'defluencia_raw'}

def records(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def parse_num(v):
    return D(v.replace('.','').replace(',','.')) if v else None

def test_bronze_html_matches_factual_extract_every_cell():
    files=list(B.glob('*.html.gz'))
    if not files:pytest.skip('No original website markup in public-only package; factual snapshot verified separately')
    cols=['reservoir_id_raw','reservoir_raw','cota_raw','volume_hm3_raw','volume_pct_raw','afluencia_raw','defluencia_raw','date_raw']
    compared=0
    for p in files:
        html=gzip.decompress(p.read_bytes()).decode('utf-8')
        tr=re.findall(r'<tr[^>]*>(.*?)</tr>',html,re.S|re.I)
        rows=[[unescape(re.sub('<[^>]*>','',s)).strip() for s in re.findall(r'<td[^>]*>(.*?)</td>',t,re.S|re.I)] for t in tr]
        rows=[r for r in rows if len(r)==8]
        bronze=records(B/(p.name.replace('.html.gz','.csv')))
        assert len(rows)==len(bronze)
        for i,(row,rd) in enumerate(zip(rows,bronze),1):
            assert row==[rd[c].strip() for c in cols];assert int(rd['source_row'])==i;compared+=8
    assert compared==8*13029


def test_all_observed_measurements_match_factual_bronze():
    m=json.loads((G/'metadata.json').read_text()); start,end=m['start'],m['end']; gold=records(G/'observations.csv'); observed=[r for r in gold if r['data_kind']=='observed']; by={(r['snapshot_id'],int(float(r['source_row']))):r for r in observed}
    counter=0
    for p in sorted(B.glob('*.csv')):
        for b in records(p):
            date=datetime.strptime(b['date_raw'],'%d/%m/%Y').date().isoformat()
            if not start<=date<=end:continue
            # Duplicate boundary date between two source requests: the approved pipeline retains exactly one row.
            g=by.get((p.stem,int(b['source_row'])))
            if not g:continue
            assert g['date']==date and g['reservoir_id']==b['reservoir_id_raw']
            for field,raw in fields.items():assert D(g[field])==parse_num(b[raw]),(date,field,g[field],b[raw])
            counter+=1
    assert counter==m['observed_rows']==13024


def test_every_system_date_from_four_real_hm3_values():
    df=records(G/'observations.csv'); source={}; systems={}; caps={'29001':D('808.04'),'29002':D('69.65'),'29003':D('96.26'),'29004':D('7.61')}; cap=sum(caps.values());assert cap==D('981.56')
    for row in df:
        if row['reservoir_id']=='sys':systems[row['date']]=row
        else:source.setdefault(row['date'],{})[row['reservoir_id']]=row;assert D(row['capacity_hm3'])==caps[row['reservoir_id']]
    assert len(source)==len(systems)==3256
    for date,src in source.items():
        sy=systems[date]; assert set(src)==set(caps); hm3=sum(D(r['volume_hm3']) for r in src.values());assert D(sy['volume_hm3'])==hm3;assert abs(D(sy['volume_pct'])-100*hm3/cap)<D('0.000000006')
    for date,pct in [('2026-11-30','60.78'),('2026-10-30','50.69'),('2025-11-30','20.99'),('2026-08-31','32.99')]: assert D(systems[date]['volume_pct']).quantize(D('.01'))==D(pct)


def test_parquet_sqlite_snapshot_consistency_all_keys():
    csv_df=pd.read_csv(G/'observations.csv');pq=pd.read_parquet(G/'observations.parquet');sort=['date','reservoir_id'];cols=['date','reservoir_id','reservoir','volume_pct','volume_hm3']
    for d in (csv_df,pq):d['date']=d['date'].astype(str);d['reservoir_id']=d['reservoir_id'].astype(str)
    pd.testing.assert_frame_equal(csv_df[cols].sort_values(sort).reset_index(drop=True),pq[cols].sort_values(sort).reset_index(drop=True),check_dtype=False,atol=1e-8)
    with sqlite3.connect(G/'water.sqlite') as con:
        assert con.execute('pragma integrity_check').fetchone()[0]=='ok';assert not list(con.execute('pragma foreign_key_check'))
        sq=pd.read_sql_query('SELECT date,reservoir_id,reservoir,volume_pct,volume_hm3 FROM v_gold_observations',con)
    sq['reservoir_id']=sq['reservoir_id'].astype(str)
    pd.testing.assert_frame_equal(csv_df[cols].sort_values(sort).reset_index(drop=True),sq[cols].sort_values(sort).reset_index(drop=True),check_dtype=False,atol=1e-8)


def test_manifest_csv_hashes_and_raw_when_present():
    m=json.loads((G/'metadata.json').read_text())
    assert hashlib.sha256((G/'observations.csv').read_bytes()).hexdigest()==m['observations_sha256']
    for s in m['snapshots']:
        f=B/(s['snapshot_id']+'.csv'); assert hashlib.sha256(f.read_bytes()).hexdigest()==s['csv_sha256']
        raw=B/(s['snapshot_id']+'.html.gz')
        if raw.exists():assert hashlib.sha256(gzip.decompress(raw.read_bytes())).hexdigest()==s['raw_sha256']
