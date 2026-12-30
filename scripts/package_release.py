"""Create deterministic private and publication-ready ZIPs without credentials."""
import argparse, hashlib, json, zipfile, fnmatch
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

EXCLUDED_DIRS={'.git','.venv','.runtime','__pycache__','.pytest_cache','.ipynb_checkpoints','node_modules'}
EXCLUDED_NAMES={'.env','.DS_Store','PACKAGE_MANIFEST.json'}
def should_include(p,public):
    if any(c in EXCLUDED_DIRS for c in p.parts) or p.name in EXCLUDED_NAMES: return False
    if p.suffix in {'.pyc','.zip','.tmp'}: return False
    if p.suffix=='.log' and not (p.parts[0]=='docs' and p.name.startswith('qa_')): return False
    if public and p.parts[:2]==('data','bronze') and (p.name.endswith('.html.gz') or p.name.endswith('.html')): return False
    if public and p.name=='prompt_mestre.md': return False
    return True

def build(out,public):
    rows=[]
    paths=sorted(p for p in ROOT.rglob('*') if p.is_file() and should_include(p.relative_to(ROOT),public))
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in paths:
            rel=p.relative_to(ROOT).as_posix(); b=p.read_bytes()
            rows.append({'path':rel,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
            info=zipfile.ZipInfo(rel,(2026,12,30,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,b)
        info=zipfile.ZipInfo('PACKAGE_MANIFEST.json',(2026,12,30,0,0,0)); info.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(info,json.dumps({'publication_ready':public,'files':rows},indent=2,ensure_ascii=False)+'\n')
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(rows)+1
        for r in rows: assert hashlib.sha256(z.read(r['path'])).hexdigest()==r['sha256']
    print(out, len(rows)+1, out.stat().st_size, hashlib.sha256(out.read_bytes()).hexdigest())

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=ROOT.parent/'AQUA_NEXUS_v1.1_entregas');args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    build(args.output/'Brazil_Water_Intelligence_Aqua_Nexus_v1.1_Privado.zip',False)
    build(args.output/'Brazil_Water_Intelligence_Aqua_Nexus_v1.1_GitHub.zip',True)
