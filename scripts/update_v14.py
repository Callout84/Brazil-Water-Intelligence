"""Manual, isolated candidate update. No fetch or write to frozen analytics or Pages."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'/'gold'
FROZEN=('observations.csv','water.sqlite','mlops.json')
FRONTEND=('meteorology_gate.json','eda.json')
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def snapshot():
    return {name:sha(DATA/name) for name in FROZEN}
def command(*parts):
    return subprocess.run([sys.executable,*parts],cwd=ROOT,check=True)
def staged_update(destination:Path, builder):
    """Publish only to an isolated local output after the builder succeeds."""
    destination=destination.resolve()
    if destination.exists(): raise FileExistsError(f'Isolated update already exists: {destination}')
    destination.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix='.staging-',dir=destination.parent))
    try:
        builder(stage)
        if destination.exists(): raise FileExistsError(destination)
        os.replace(stage,destination)
    except BaseException:
        shutil.rmtree(stage,ignore_errors=True)
        raise
    return destination
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--train-candidate',action='store_true',help='Explicit isolated candidate training; never modifies champion')
    p.add_argument('--out',default='.runtime/v14_updates/manual',help='New directory within .runtime/v14_updates')
    args=p.parse_args()
    before=snapshot()
    command('scripts/verify_checkpoint.py')
    meteorology=json.loads((ROOT/'data/analytical_v14/meteorology_gate.json').read_text())
    existing=json.loads((ROOT/'data/experimental/v1.4/predictive_water.json').read_text())
    # A new weather source requires independently verified licensing, geographic
    # coverage, observation availability and data quality before it enters a model.
    # Manual updates here operate only on the frozen SAR snapshot.
    if not args.train_candidate:
        print(json.dumps({'status':'verified_frozen_snapshot','weather_gate':meteorology.get('status'),'data_sha256':before,'candidate_snapshot_present':bool(existing),'champion':'preserved (Ridge v2)','automatic_promotion':False},ensure_ascii=False,indent=2))
        return
    out=(ROOT/args.out).resolve()
    allowed=(ROOT/'.runtime/v14_updates').resolve()
    if allowed not in out.parents: raise ValueError('Candidate output must be beneath .runtime/v14_updates')
    registry=allowed/'registries'/out.name/'v14-candidates'
    if registry.exists():raise FileExistsError(f'Isolated registry already exists: {registry}')
    def build(stage):
        result=stage/'predictive_water.json'
        # MLflow local artifact URIs are absolute; keep registry at its permanent
        # isolated path while atomically publishing only reviewed result files.
        command('scripts/predictive_v14.py','--output',str(result),'--registry-dir',str(registry),'--registry-audit',str(stage/'registry_audit.json'))
        assert result.exists() and json.loads(result.read_text()), 'Candidate result absent'
        assert (stage/'registry_audit.json').is_file(), 'Candidate registry audit absent'
        if snapshot()!=before: raise RuntimeError('Frozen data integrity changed')
        command('scripts/verify_checkpoint.py')
        (stage/'update_manifest.json').write_text(json.dumps({'status':'experimental_candidate_only','source_sha256':before,'predictive_sha256':sha(result),'weather_gate':meteorology.get('status'),'promotion_authorized':False,'pages_published':False},indent=2)+'\n')
    try:
        destination=staged_update(out,build)
    except BaseException:
        shutil.rmtree(registry,ignore_errors=True)
        raise
    print('Isolated candidate available for independent review:',destination, '; registry:',registry)
if __name__=='__main__':main()
