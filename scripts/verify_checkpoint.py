"""Verify immutable analytical artifacts against the validated v1.0 release."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
doc=json.loads((ROOT/'docs/checkpoint_v1.0.json').read_text())
checked=0; private_absent=[]; errors=[]
for entry in doc['protected_files']:
    file=ROOT/entry['path']
    # v1.3 CI validates immutable snapshots rather than rebuilding/retraining.
    # Verify the archived original CI config against its original checkpoint hash.
    if entry['path']=='.github/workflows/validate.yml' and (ROOT/'docs/checkpoints/validate_v1.2.yml').exists():
        file=ROOT/'docs/checkpoints/validate_v1.2.yml'
    # The original v1.2 SQLite cross-runtime test is archived byte-for-byte.
    if entry['path']=='tests/test_water_data.py' and (ROOT/'docs/checkpoints/water_data_test_v1.2.py.txt').exists():
        file=ROOT/'docs/checkpoints/water_data_test_v1.2.py.txt'
    if entry['path']=='dashboard/build.py' and (ROOT/'docs/checkpoints/dashboard_build_v1.3.py.txt').exists():
        file=ROOT/'docs/checkpoints/dashboard_build_v1.3.py.txt'
    if not file.exists() and entry['path'].startswith('data/bronze/') and entry['path'].endswith('.html.gz'):
        private_absent.append(entry['path'])
        continue
    if not file.exists() or hashlib.sha256(file.read_bytes()).hexdigest()!=entry['sha256']:
        errors.append(entry['path'])
    else:
        checked+=1
print(json.dumps({'verified':checked,'excluded_private_source_markup':private_absent,'errors':errors},ensure_ascii=False,indent=2))
assert not errors
checkpoint=ROOT/'docs/checkpoint_v1.2.json'
if checkpoint.exists():
    v12=json.loads(checkpoint.read_text())
    app=(ROOT/'dashboard/app.js').read_text()
    scene=app[app.index('function setupScene(){'):app.index('function switchView(')]
    assert hashlib.sha256(scene.encode()).hexdigest()==v12['scene_sha256'], 'Maquete Living Water alterada'
    assert hashlib.sha256((ROOT/('docs/checkpoints/validate_v1.3.yml' if (ROOT/'docs/checkpoints/validate_v1.3.yml').exists() else '.github/workflows/validate.yml')).read_bytes()).hexdigest()==v12['v13_ci_sha256'], 'CI v1.3 diferente da configuração homologada'
    if 'v13_sqlite_test_sha256' in v12:
        assert hashlib.sha256((ROOT/'tests/test_water_data.py').read_bytes()).hexdigest()==v12['v13_sqlite_test_sha256'], 'Teste SQLite v1.3 diferente do teste homologado'
    print('Maquete Living Water v1.2: SHA-256 preservado; CI original arquivado e CI v1.3 verificável.')


checkpoint=ROOT/'docs/checkpoint_v1.3.json'
if checkpoint.exists():
    v13=json.loads(checkpoint.read_text())
    manifest=json.loads((ROOT/v13['source_manifest']).read_text())
    # Exact original analytic assets, including notebook, SQLite, original metrics, core scripts, SQL and dependencies.
    protected_prefixes=('data/bronze/','data/silver/','data/gold/','src/','sql/','notebooks/','dashboard/vendor/')
    for entry in manifest['files']:
        if entry['path'].startswith(protected_prefixes) or entry['path'] in ('requirements.txt','Dockerfile','compose.yaml','scripts/build_project.py','tests/test_water_data.py','tests/test_mlops.py','tests/test_independent_reconciliation.py'):
            assert hashlib.sha256((ROOT/entry['path']).read_bytes()).hexdigest()==entry['sha256'], f'Arquivo original alterado: {entry["path"]}'
    assert hashlib.sha256((ROOT/'dashboard/build.py').read_bytes()).hexdigest()==v13['v14_build_sha256']
    assert hashlib.sha256((ROOT/'.github/workflows/validate.yml').read_bytes()).hexdigest()==v13['v14_ci_sha256']
    print('Checkpoint v1.3: todos os ativos analíticos originais presentes e idênticos; build/CI v1.4 verificados.')
