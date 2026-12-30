"""Verify immutable analytical artifacts against the validated v1.0 release."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
doc=json.loads((ROOT/'docs/checkpoint_v1.0.json').read_text())
checked=0; private_absent=[]; errors=[]
for entry in doc['protected_files']:
    file=ROOT/entry['path']
    if not file.exists() and entry['path'].startswith('data/bronze/') and entry['path'].endswith('.html.gz'):
        private_absent.append(entry['path'])
        continue
    if not file.exists() or hashlib.sha256(file.read_bytes()).hexdigest()!=entry['sha256']:
        errors.append(entry['path'])
    else:
        checked+=1
print(json.dumps({'verified':checked,'excluded_private_source_markup':private_absent,'errors':errors},ensure_ascii=False,indent=2))
assert not errors
