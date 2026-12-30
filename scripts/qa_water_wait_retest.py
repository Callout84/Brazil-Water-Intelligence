import sys,os,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from qa_dashboard import setup,LAUNCH,click
from playwright.sync_api import sync_playwright
checks=[]
def ck(n,v,d): 
    checks.append({'name':n,'pass':bool(v),'detail':d});print(n,v,d,flush=True)
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ['CHROMIUM'],args=LAUNCH+['--single-process'],headless=True)
    ctx,pg,errors,net,console=setup(browser,ROOT/'index.html',1920,1080)
    click(pg,'#waterMotionToggle')
    after=pg.evaluate('aquaNexus.snapshot().scene')
    click(pg,'#waterMotionToggle')
    pg.wait_for_function('(t) => { const s=aquaNexus.snapshot().scene; return s.motionEnabled && s.animationTime>t; }',arg=after['animationTime'],timeout=60000)
    resumed=pg.evaluate('aquaNexus.snapshot().scene')
    ck('Animar água retoma movimento sem mudar KPI',resumed['motionEnabled'] and resumed['animationTime']>after['animationTime'] and resumed['volumePct']==after['volumePct'],{'before':after['animationTime'],'after':resumed['animationTime'],'volumePct':resumed['volumePct']})
    pg.emulate_media(reduced_motion='reduce')
    pg.wait_for_function('!aquaNexus.snapshot().scene.motionEnabled',timeout=60000)
    ck('Movimento reduzido pausa automaticamente',not pg.evaluate('aquaNexus.snapshot().scene')['motionEnabled'],{'console':console,'errors':errors,'net':net})
    assert not errors and not net and not console
    browser.close()
(ROOT/'docs/qa_wait_retest_v12.json').write_text(json.dumps({'checks':checks,'passed':sum(c['pass'] for c in checks),'total':len(checks)},indent=2)+'\n')
assert all(c['pass'] for c in checks)
