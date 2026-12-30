"""Independent scientific checks of the frozen experimental v1.4 candidates."""
from __future__ import annotations
from pathlib import Path
import json
import math
import tempfile
import unittest

import numpy as np
import pandas as pd
from scripts import predictive_v14 as p
from src import mlops as legacy

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'data/experimental/v1.4'
SOURCE=ROOT/'data/gold/observations.csv'
SNAPSHOT=ROOT/'data/gold/mlops.json'

class PredictiveV14(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads((ART/'predictive_water.json').read_text())
        cls.audit=json.loads((ART/'registry_audit.json').read_text())
        cls.raw=pd.read_csv(SOURCE)
        cls.clean,cls.quality=p.validate_observations(cls.raw)
        cls.features=legacy.build_features(cls.clean)
        cls.old=json.loads(SNAPSHOT.read_text())

    def test_frozen_dataset_champion_and_registry_isolation(self):
        self.assertEqual(self.data['dataset_sha256'],p.digest(SOURCE))
        self.assertEqual(self.data['champion_snapshot_sha256'],p.digest(SNAPSHOT))
        self.assertEqual(self.data['champion_protected'],{'model':'ridge','version':'2'})
        self.assertEqual(self.old['active_version'],'2')
        self.assertFalse(self.audit['champion_modified'])
        self.assertEqual(self.audit['run_count'],15)
        self.assertEqual(self.audit['registered_model_count'],5)
        self.assertEqual(len({r['run_id'] for r in self.audit['runs']}),15)
        self.assertTrue(all(r['status']=='FINISHED' for r in self.audit['runs']))
        self.assertTrue(all(r['aliases']==[] and r['approval']=='experimental_pending' and r['load_probe_verified'] for r in self.audit['versions']))
        self.assertEqual(self.audit['events'],[])
        self.assertEqual(self.data['status'],'experimental_only')
        self.assertFalse(self.data['protocol']['meteorology_used'])
        self.assertFalse(self.data['protocol']['holdout_independence_for_promotion'])

    def test_all_series_partitions_and_exact_observed_backtest(self):
        self.assertEqual([r['reservoir'] for r in self.data['series']],list(p.SCOPES))
        for series in self.data['series']:
            with self.subTest(scope=series['reservoir']):
                windows=series['windows'];phases=p.partition(self.features[self.features.reservoir==series['reservoir']],self.data['data_end'])
                self.assertEqual({k:p.describe(v) for k,v in phases.items()},windows)
                for left,right in zip(windows,list(windows)[1:]):
                    self.assertLess(windows[left]['target_end'],windows[right]['origin_start'])
                    self.assertGreater((pd.Timestamp(windows[right]['origin_start'])-pd.Timestamp(windows[left]['origin_end'])).days,7)
                pred=pd.DataFrame(series['holdout_predictions'])
                self.assertEqual(len(pred),358)
                self.assertTrue(((pd.to_datetime(pred.target)-pd.to_datetime(pred.origin)).dt.days==7).all())
                self.assertFalse(pred.origin.duplicated().any())
                obs=self.clean[self.clean.reservoir==series['reservoir']].set_index(self.clean[self.clean.reservoir==series['reservoir']].date.dt.strftime('%Y-%m-%d'))
                np.testing.assert_allclose(pred.actual_pct,obs.loc[pred.target,'volume_pct'].values,atol=5.1e-9,rtol=0)
                np.testing.assert_allclose(pred.baseline_pct,obs.loc[pred.origin,'volume_pct'].values,atol=5.1e-9,rtol=0)
                selected=series['selected_model']
                dev=[m for m in series['metrics'] if m['phase']=='development']
                self.assertEqual({m['model'] for m in dev},set(p.MODEL_NAMES))
                self.assertEqual(min(dev,key=lambda m:(m['mae'],p.MODEL_NAMES.index(m['model'])))['model'],selected)
                for model,col in ((selected,'forecast_pct'),('persistencia','baseline_pct')):
                    expected=next(m for m in series['metrics'] if m['phase']=='holdout' and m['model']==model)
                    actual=p.errors(pred.actual_pct,pred[col])
                    for key in ('mae','rmse','bias'): self.assertAlmostEqual(expected[key],actual[key],places=7)
                self.assertEqual(sum(m['n'] for m in series['monthly_backtest']),len(pred))
                self.assertFalse(series['promotion']['eligible'])

    def test_future_perturbation_does_not_change_inputs_or_earlier_predictions(self):
        # Perturb only holdout outcomes in one real series. Feature lookup and
        # all fit/selection/calibration inputs must remain byte-equivalent.
        f=self.clean[self.clean.reservoir=='Jaguari-Jacareí'].copy()
        cut=pd.Timestamp('2025-11-30')
        altered=f.copy();altered.loc[altered.date>cut,'volume_pct']+=1000
        before=legacy.build_features(f);after=legacy.build_features(altered)
        a=p.partition(before,self.data['data_end']);b=p.partition(after,self.data['data_end'])
        for phase in ('train','development','calibration'):
            pd.testing.assert_frame_equal(a[phase],b[phase])
        # Reuse single small Ridge fit on each unchanged training partition.
        m1=legacy.make_estimator('ridge').fit(a['train'][legacy.FEATURES],a['train'].actual_pct)
        m2=legacy.make_estimator('ridge').fit(b['train'][legacy.FEATURES],b['train'].actual_pct)
        np.testing.assert_array_equal(m1.predict(a['calibration'][legacy.FEATURES]),m2.predict(b['calibration'][legacy.FEATURES]))
        # Exact calendar lag, not row offsets: dropping one observation prevents
        # use of a 7-day lag at its dependent origin.
        missing=f[f.date!=pd.Timestamp('2020-04-02')]
        x=legacy.build_features(missing)
        self.assertFalse((x.date==pd.Timestamp('2020-04-09')).any())

    def test_intervals_coverage_width_and_calibration_independence(self):
        for series in self.data['series']:
            with self.subTest(scope=series['reservoir']):
                hold=pd.DataFrame(series['holdout_predictions'])
                for item,prefix in zip(series['intervals'],('residual','conformal')):
                    self.assertEqual(item['status'],'historical_experimental_only')
                    self.assertFalse(item['approved_for_forecast'])
                    self.assertEqual(item['calibration_n'],series['windows']['calibration']['n'])
                    self.assertEqual(item['nominal_coverage'],.90)
                    lo,hi=hold[f'{prefix}_low'],hold[f'{prefix}_high']
                    self.assertTrue((lo<=hi).all() and lo.ge(0).all() and hi.le(100).all())
                    self.assertAlmostEqual(item['width_mean'],float((hi-lo).mean()),places=7)
                    covered=((hold.actual_pct>=lo)&(hold.actual_pct<=hi)).sum()
                    self.assertEqual(item['covered_n'],covered)
                    self.assertAlmostEqual(item['coverage'],covered/len(hold),places=7)
                    for group_key in ('by_season','by_drift'):
                        self.assertEqual(sum(g['n'] for g in item[group_key]),len(hold))
                        self.assertEqual(sum(g['covered_n'] for g in item[group_key]),covered)
                    if prefix=='conformal': self.assertEqual(item['conformal_rank'],math.ceil((item['calibration_n']+1)*.9))
        actual=np.arange(100,dtype=float);forecast=actual+np.arange(100)/100
        first,rank=p.interval_offsets(actual,forecast)
        self.assertEqual(rank,91);self.assertAlmostEqual(first['temporal_split_conformal'][1],.90)
        # Evaluating a shifted future set cannot refit calibration scores.
        lo,hi=p.bounds(np.full(100,50.),first['temporal_split_conformal'])
        self.assertEqual(p.interval_score(np.full(100,70.),lo,hi)['coverage'],0.)
        self.assertEqual(first,p.interval_offsets(actual,forecast)[0])

    def test_quality_rejection_and_aggregate_reconciliation(self):
        self.assertLessEqual(self.quality['aggregate_reconciliation_max_abs_pp'],1e-7)
        self.assertTrue(all(v==0 for v in self.quality['missing_calendar_days'].values()))
        f=self.raw.copy();f.loc[0,'volume_pct']=float('nan')
        with self.assertRaises(ValueError): p.validate_observations(f)
        with self.assertRaises(ValueError): p.validate_observations(pd.concat([self.raw,self.raw.iloc[[0]]]))
        f=self.raw.copy();f.loc[f.reservoir=='Sistema Cantareira','volume_pct']+=.1
        with self.assertRaises(ValueError): p.validate_observations(f)
        self.assertEqual(self.data['cross_series']['status'],'diagnostic_only_not_hierarchically_reconciled')
        scopes=self.data['series'];weighted=sum(r['next_forecast']['derived_hm3'] for r in scopes[:-1])/scopes[-1]['capacity_hm3']*100
        self.assertAlmostEqual(weighted,self.data['cross_series']['weighted_individual_pct'],places=7)

    def test_promotion_requires_all_gates_not_only_drift(self):
        criteria=dict(data_quality_passed=True,new_dataset=True,new_calendar_days=365,minimum_new_days=365,
          independent_holdout=True,dev_mae_improves_baseline_5pct=True,holdout_not_worse_baseline=True,
          beats_incumbent_on_new_holdout=True,human_approval=True)
        self.assertTrue(p.promotion_policy(criteria)[0])
        for gate in criteria:
            if gate=='minimum_new_days': continue
            with self.subTest(gate=gate):
                invalid={**criteria,gate:0 if gate=='new_calendar_days' else False,'drift_high':True}
                self.assertFalse(p.promotion_policy(invalid)[0])
        self.assertTrue(all(not r['promotion']['eligible'] and not r['promotion']['criteria']['independent_holdout'] for r in self.data['series']))

    def test_real_isolated_registry_rollback_blocks_unapproved(self):
        # Use a separate temporary registry and the existing production-safe
        # alias activation guard, never the real operational runtime.
        from mlflow.tracking import MlflowClient
        with tempfile.TemporaryDirectory() as t:
            runtime=Path(t)
            uri=f'sqlite:///{runtime/"test.sqlite"}'
            client=MlflowClient(tracking_uri=uri,registry_uri=uri)
            client.create_registered_model(legacy.MODEL_NAME)
            for i,approval in enumerate(('approved','approved','candidate'),start=1):
                path=runtime/f'artifact-{i}';path.mkdir()
                ver=client.create_model_version(legacy.MODEL_NAME,path.as_uri())
                client.set_model_version_tag(legacy.MODEL_NAME,str(ver.version),'approval',approval)
            legacy.activate(client,runtime,'1','initialize','fixture')
            legacy.activate(client,runtime,'2','promote','fixture')
            self.assertEqual(legacy.champion(client),'2')
            with self.assertRaises(ValueError): legacy.activate(client,runtime,'3','rollback','fixture rejected')
            self.assertEqual(legacy.champion(client),'2')
            legacy.activate(client,runtime,'1','rollback','fixture approved rollback')
            self.assertEqual(legacy.champion(client),'1')
            ledger=json.loads((runtime/'events.json').read_text())
            self.assertEqual([r['event'] for r in ledger],['initialize','promote','rollback'])
            self.assertEqual(ledger[-1]['previous_version'],'2')
            self.assertEqual(ledger[-1]['version'],'1')

if __name__=='__main__':unittest.main()
