"""Validate and execute exact code cells of v1.4 notebook locally, without Colab claims."""
from pathlib import Path
import hashlib,json,os
import nbformat
from IPython.core.interactiveshell import InteractiveShell
from IPython.utils.capture import capture_output
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
p=ROOT/'notebooks/AQUA_NEXUS_v1.4_Colab.ipynb'
nb=nbformat.read(p,as_version=4);nbformat.validate(nb)
shell=InteractiveShell.instance();results=[]
for i,c in enumerate(nb.cells):
    if c.cell_type!='code':continue
    with capture_output() as cap: r=shell.run_cell(c.source,store_history=False)
    if not r.success: print(cap.stdout,cap.stderr);raise RuntimeError(f'Notebook cell {i}: {r.error_before_exec or r.error_in_exec}')
    results.append({'cell':i,'passed':True,'output_tail':cap.stdout[-350:]})
    print(f'PASS notebook cell {i}',flush=True)
out={'notebook_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'cell_count':len(results),'passed':len(results),'runtime':'IPython local; não Google Colab remoto','cells':results}
(ROOT/'docs/qa_notebook_v14.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('TOTAL',len(results))
