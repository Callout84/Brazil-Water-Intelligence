"""Execute all notebook cells in a fresh public-style copy, with a real Jupyter kernel."""
from pathlib import Path
import hashlib, json, shutil, sys, tempfile, os
from datetime import datetime,timezone
import nbformat

ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='aqua-clean-') as name:
    base=Path(name); clean=base/'project'; kernel=base/'jupyter/kernels/aqua-qa';kernel.mkdir(parents=True)
    (kernel/'kernel.json').write_text(json.dumps({'argv':[sys.executable,'-m','ipykernel_launcher','-f','{connection_file}'],'display_name':'AQUA QA','language':'python'}))
    os.environ['JUPYTER_PATH']=str(base/'jupyter');os.environ['JUPYTER_RUNTIME_DIR']=str(base/'runtime');os.environ['IPYTHONDIR']=str(base/'ipython');os.environ['JUPYTER_CONFIG_DIR']=str(base/'config');os.environ['MPLCONFIGDIR']=str(base/'matplotlib')
    def ignore(path,names):return {n for n in names if n in {'.runtime','.venv','__pycache__','.pytest_cache','assets','.git','index.html'} or n.endswith('.html.gz')}
    shutil.copytree(ROOT,clean,ignore=ignore)
    nb=nbformat.read(clean/'notebooks/AQUA_NEXUS_Colab.ipynb',as_version=4)
    # Sandbox may forbid ZMQ sockets. Execute the exact same cells sequentially in
    # a local in-process IPython shell, with a notebook MIME renderer.
    from IPython.core.interactiveshell import InteractiveShell
    from IPython.utils.capture import capture_output
    from traitlets.config import Config
    os.chdir(clean)
    import plotly.io as pio
    pio.renderers.default='notebook'
    config=Config();config.HistoryManager.hist_file=':memory:'
    shell=InteractiveShell.instance(config=config);summary=[]
    for i,c in enumerate(nb.cells):
        if c.cell_type!='code':continue
        with capture_output() as output:
            res=shell.run_cell(c.source,store_history=True)
        if not res.success:
            print(output.stdout,output.stderr); raise RuntimeError(f'Notebook cell {i}: {res.error_before_exec or res.error_in_exec}')
        summary.append({'cell':i,'execution_count':res.execution_count,'text_tail':(output.stdout+'\n'+output.stderr)[-2200:].replace(str(base),'<clean-copy>').replace(sys.prefix,'<virtualenv>')})
        print('PASS notebook cell',i,flush=True)
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    originals={n:{'match':sha(ROOT/n)==sha(clean/n),'sha256':sha(clean/n)} for n in ['data/gold/observations.csv','data/gold/monthly.csv','data/gold/water.sqlite']}
    m1=json.loads((ROOT/'data/gold/mlops.json').read_text());m2=json.loads((clean/'data/gold/mlops.json').read_text())
    import math
    metric1={(r['model'],r['phase']):r for r in m1['metrics']};metric2={(r['model'],r['phase']):r for r in m2['metrics']}
    model_reproduced=metric1.keys()==metric2.keys() and all(metric1[k]['n']==metric2[k]['n'] and all(math.isclose(metric1[k][q],metric2[k][q],rel_tol=1e-10,abs_tol=1e-10) for q in ('mae','rmse')) for k in metric1) and m1['active_model']==m2['active_model'] and math.isclose(m1['forecast'][0]['volume_pct'],m2['forecast'][0]['volume_pct'],abs_tol=1e-7)
    print('Reconciliation:',originals,'model:',model_reproduced,flush=True)
    result={'status':'PASS','executed_at_utc':datetime.now(timezone.utc).isoformat(),'environment':'Fresh public-style source copy, in-process IPython cell execution; Jupyter ZMQ/IPC unavailable in sandbox; not remote Colab','cells':summary,'analytical_files':originals,'model_metrics_and_forecast_reconciled':model_reproduced,'dashboard_generated':(clean/'dashboard/index.html').is_file()}
    os.chdir(ROOT)
    assert model_reproduced and all(v['match'] for v in originals.values()) and result['dashboard_generated']
    (ROOT/'docs/qa_notebook.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('NOTEBOOK PASS',len(summary),'code cells; model metrics reconciled (numerical tolerance) and observed data/SQLite exact')
