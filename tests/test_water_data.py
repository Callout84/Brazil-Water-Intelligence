import csv
import gzip
import hashlib
import json
import pathlib
import shutil
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import pandas as pd
from src.water_data import ROOT,DATA,RESERVOIRS,START,END,build,clean_snapshots,parse_html,prepare_bronze

class WaterQualityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gold=pd.read_csv(DATA/'gold/observations.csv',dtype={'reservoir_id':str})
        cls.audit=json.loads((DATA/'gold/audit.json').read_text())
        cls.manifest=json.loads((DATA/'bronze/manifest.json').read_text())['snapshots']
        cls.db=DATA/'gold/water.sqlite'
    def test_sha256_snapshot_and_count(self):
        for m in self.manifest:
            with self.subTest(snapshot=m['snapshot_id']):
                p=DATA/'bronze'/m['source_csv']
                self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),m['csv_sha256'])
                with p.open(encoding='utf8') as f:
                    self.assertEqual(len(list(csv.DictReader(f))),m['raw_rows'])
                p=DATA/'bronze'/m['raw_html_private']
                if p.exists():
                    self.assertEqual(hashlib.sha256(gzip.decompress(p.read_bytes())).hexdigest(),m['raw_sha256'])
    def test_raw_measurements_exact_to_silver(self):
        silver,_man,audit=clean_snapshots(DATA)
        self.assertEqual(audit['source_rows'],13029)
        self.assertEqual(audit['excluded_out_of_range'],5)
        self.assertEqual(audit['duplicate_rows_removed'],0)
        self.assertEqual(len(silver),13024)
        self.assertEqual(int(silver[['volume_pct','volume_hm3','cota_m','afluencia_m3s','defluencia_m3s']].isna().sum().sum()),0)
        for m in self.manifest:
            p=DATA/'bronze'/m['source_csv']
            raw=pd.read_csv(p)
            rows=silver[silver.snapshot_id==m['snapshot_id']].merge(raw,on='source_row')
            self.assertTrue((rows.volume_pct==rows.volume_pct_raw.str.replace(',','.',regex=False).astype(float)).all())
            self.assertTrue((rows.volume_hm3==rows.volume_hm3_raw.str.replace(',','.',regex=False).astype(float)).all())
    def test_coverage_and_uniqueness(self):
        expected=set(pd.date_range(START,END).strftime('%Y-%m-%d'))
        self.assertEqual(len(expected),3256)
        self.assertEqual(len(self.gold),16280)
        self.assertFalse(self.gold.duplicated(['date','reservoir_id']).any())
        for name,rows in self.gold.groupby('reservoir_id'):
            self.assertEqual(set(rows.date),expected)
    def test_weighted_system_volume(self):
        observed=self.gold[self.gold.reservoir_id!='sys']
        aggregate=self.gold[self.gold.reservoir_id=='sys'].set_index('date')
        total=observed.groupby('date').volume_hm3.sum()
        self.assertTrue(((aggregate.volume_hm3-total).abs()<1e-7).all())
        self.assertTrue(((aggregate.volume_pct-total/sum(r[1] for r in RESERVOIRS.values())*100).abs()<1e-7).all())
        self.assertTrue(aggregate[['cota_m','afluencia_m3s','defluencia_m3s']].isna().all().all())
    def test_independent_ana_bulletins(self):
        system=self.gold[self.gold.reservoir_id=='sys'].set_index('date')
        for day,reported in {'2025-11-30':20.99,'2026-08-31':32.99,'2026-10-30':50.69,'2026-11-30':60.78}.items():
            self.assertEqual(round(system.loc[day,'volume_pct'],2),reported)
    def test_sql_integrity_and_views(self):
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])
            self.assertEqual(db.execute('SELECT COUNT(*) FROM fact_observations').fetchone()[0],13024)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM v_system_volume').fetchone()[0],3256)
            sql=pd.read_sql_query('SELECT * FROM v_gold_observations ORDER BY date,reservoir_id',db)
            self.assertTrue(((sql.volume_pct-self.gold.volume_pct).abs()<1e-7).all())
            self.assertEqual(db.execute('SELECT COUNT(*) FROM v_daily_change WHERE gap_days>1').fetchone()[0],0)
    def test_missing_measurement_never_becomes_zero_aggregate(self):
        with sqlite3.connect(':memory:') as db:
            with sqlite3.connect(self.db) as source: source.backup(db)
            db.execute("DELETE FROM fact_observations WHERE date='2026-11-30' AND reservoir_id='29002'")
            self.assertEqual(db.execute("SELECT * FROM v_system_volume WHERE date='2026-11-30'").fetchall(),[])
            self.assertEqual(db.execute("SELECT COUNT(*) FROM fact_observations WHERE date='2026-11-30'").fetchone()[0],3)
            db.execute("UPDATE fact_observations SET volume_hm3=NULL WHERE date='2026-11-29' AND reservoir_id='29002'")
            self.assertEqual(db.execute("SELECT * FROM v_system_volume WHERE date='2026-11-29'").fetchall(),[])
    def test_parquet_csv_reconcile(self):
        p=pd.read_parquet(DATA/'gold/observations.parquet')
        self.assertEqual(len(p),len(self.gold))
        self.assertTrue(((p.volume_pct-self.gold.volume_pct).abs()<1e-7).all())
        self.assertEqual(p.reservoir.tolist(),self.gold.reservoir.tolist())
    def test_schema_changes_rejected(self):
        for bad in [b'',b'<html>no table</html>',b'<tr><td class="text-center coluna_8">11/11/2026</td></tr>']:
            with self.assertRaises(ValueError): parse_html(bad)
    def test_clean_offline_rebuild_and_cached_fetch(self):
        with tempfile.TemporaryDirectory() as t:
            base=pathlib.Path(t)
            (base/'bronze').mkdir()
            for p in (DATA/'bronze').glob('*.csv'): shutil.copy2(p,base/'bronze'/p.name)
            shutil.copy2(DATA/'bronze/manifest.json',base/'bronze/manifest.json')
            with patch('urllib.request.urlopen',side_effect=RuntimeError('network disabled')):
                prepare_bronze(base)
                build(base)
            for filename in ['observations.csv','monthly.csv','water.sqlite','audit.json','metadata.json']:
                self.assertEqual((base/'gold'/filename).read_bytes(),(DATA/'gold'/filename).read_bytes(),filename)
            # A corrupted Bronze factual cache must never be silently accepted.
            f=next((base/'bronze').glob('*.csv'))
            f.write_bytes(f.read_bytes()+b'\n')
            with self.assertRaises(ValueError): clean_snapshots(base)
    def test_source_unavailable_without_cache(self):
        with tempfile.TemporaryDirectory() as t:
            base=pathlib.Path(t)
            with patch('urllib.request.urlopen',side_effect=TimeoutError('source unavailable')):
                with self.assertRaises(TimeoutError): prepare_bronze(base)
            self.assertFalse((base/'bronze/manifest.json').exists())
            self.assertFalse((base/'gold/observations.csv').exists())
    def test_audit_flags_not_silently_overwritten(self):
        self.assertEqual(self.audit['capacity_reconciliation_flag_count'],226)
        self.assertLess(self.audit['max_abs_reported_vs_hm3_pct_diff'],0.09)
        row=self.audit['capacity_reconciliation_flags'][0]
        filtered=self.gold[(self.gold.date==row['date'])&(self.gold.reservoir_id==row['reservoir_id'])]
        self.assertEqual(filtered.iloc[0].volume_pct,row['volume_pct'])
if __name__=='__main__': unittest.main()
