"""Focused v1.3 MLOps UI QA against the actual offline compiled entrypoint.

Runs no training, writes no analytical snapshot, and uses altered in-memory
objects only for pure eligibility/missing-data edge cases.
"""
import argparse
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
SNAPSHOT=json.loads((ROOT/'data/gold/mlops.json').read_text(encoding='utf-8'))
APP=(ROOT/'dashboard/app.js').read_text(encoding='utf-8')
DERIVE=re.search(r'// MLOPS_AUDIT_BEGIN([\s\S]*?)// MLOPS_AUDIT_END',APP).group(1).strip()
CHECKS=[]

def check(name, condition):
    assert condition, name
    CHECKS.append(name)
    print('PASS',name,flush=True)

def num(text):
    return float(text.replace('+','').replace('%','').replace('.','').replace(',','.'))

def main(out=None):
    path=ROOT/'index.html'
    check('HTMLs identical',path.read_bytes()==(ROOT/'dashboard/index.html').read_bytes())
    args=['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-gpu-sandbox']
    binary=os.environ.get('CHROMIUM')
    if binary: args.append('--single-process')
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=binary or None,args=args,headless=True)
        context=browser.new_context(viewport={'width':1280,'height':720},locale='pt-BR',reduced_motion='reduce')
        errors=[]; remotes=[]
        context.route('**/*',lambda route:(remotes.append(route.request.url),route.abort())[-1] if urlsplit(route.request.url).scheme in ('http','https') else route.continue_())
        page=context.new_page()
        page.on('pageerror',lambda error: errors.append(str(error)))
        page.goto(path.as_uri(),wait_until='load',timeout=120000)
        page.locator('[data-view=mlops]').click()
        page.wait_for_function("document.querySelector('#driftPlot').data?.length===3")
        check('Champion identity and real active version','ridge' in page.locator('#mlSummary').inner_text().lower() and 'v2' in page.locator('#mlSummary').inner_text())
        criteria=page.locator('#retrainEligibility .ml-gate')
        check('Four separately visible eligibility criteria',criteria.count()==4)
        check('Dataset criterion from snapshot','SHA inalterado' in criteria.nth(0).inner_text() and 'Não atingido' in criteria.nth(0).inner_text())
        check('Minimum days criterion from monitor','0 / 365' in criteria.nth(1).inner_text() and 'Não atingido' in criteria.nth(1).inner_text())
        check('Drift criterion from consecutive real windows','Atingido' in criteria.nth(2).inner_text() and '10/2026' in criteria.nth(2).inner_text() and '11/2026' in criteria.nth(2).inner_text())
        check('Technical/operational decision separated','bloqueio técnico' in criteria.nth(3).inner_text() and 'Nenhuma ação' in criteria.nth(3).inner_text() and 'autorização operacional' in criteria.nth(3).inner_text())
        check('Detailed real reasons instead of only drift alert','SHA inalterado' in page.locator('#retrainEligibility .ml-reasons').inner_text() and '0 / 365' in page.locator('#retrainEligibility .ml-reasons').inner_text())
        check('No action control in eligibility panel',page.locator('#retrainEligibility button').count()==0)

        expected=[]
        for phase in ('development','holdout'):
            base=next(r for r in SNAPSHOT['metrics'] if r['model']=='persistencia' and r['phase']==phase)
            champ=next(r for r in SNAPSHOT['metrics'] if r['model']==SNAPSHOT['active_model'] and r['phase']==phase)
            for metric in ('mae','rmse'):
                expected.append((metric,base[metric],champ[metric],100*(base[metric]-champ[metric])/base[metric]))
        observed=page.locator('#comparisonTable tbody tr')
        check('Four independent metric/partition comparisons',observed.count()==4)
        for i,(metric,b,c,improvement) in enumerate(expected):
            cells=observed.nth(i).locator('td').all_inner_texts()
            check('Actual MAE/RMSE comparison '+str(i+1),metric.upper() in cells[1] and abs(num(cells[2])-b)<.00051 and abs(num(cells[3])-c)<.00051 and abs(num(cells[4])-improvement)<.051)
        check('Candidate metrics preserved',page.locator('#metricsTable tbody tr').count()==len(SNAPSHOT['metrics']))
        page.locator('.ml-all-metrics summary').click()
        check('Candidate details expand and remain legible',page.locator('#metricsTable').is_visible())
        page.locator('.ml-all-metrics summary').click()

        drift=page.evaluate("document.querySelector('#driftPlot').data.map(t=>({x:t.x,y:t.y,name:t.name}))")
        check('Real monthly drift observations and thresholds',drift[0]['x']==[r['window_end'] for r in SNAPSHOT['drift']] and drift[0]['y']==[r['psi'] for r in SNAPSHOT['drift']] and set(drift[1]['y'])=={.25} and set(drift[2]['y'])=={.10})
        check('Actual experiments (runs and partition status)',page.locator('#trainTable tbody tr').count()==len(SNAPSHOT['experiments']) and '3 runs únicos' in page.locator('#runSummary').inner_text() and 'Concluído' in page.locator('#trainTable').inner_text())
        check('Actual model versions retained',page.locator('#versionTable tbody tr').count()==len(SNAPSHOT['versions']))
        check('Exact event count and no invented rollback',page.locator('#promotionTable tbody tr').count()==len(SNAPSHOT['promotions']) and 'Rollback: 0' in page.locator('#eventSummary').inner_text() and 'Nenhum rollback registrado' in page.locator('#eventSummary').inner_text())
        check('Registered rejection reason retained','holdout não consultado' in page.locator('#promotionTable').inner_text())

        # Execute the exact pure function compiled into the entrypoint against
        # in-memory fixtures. Source equality is confirmed before evaluating.
        check('Audit helper present in compiled entrypoint',page.evaluate("(s)=>Array.from(document.scripts).some(x=>x.textContent.includes(s))",DERIVE))
        evaluate="([source,value])=>{const f=eval('('+source+')');return f(value)}"
        actual=page.evaluate(evaluate,[DERIVE,SNAPSHOT])
        check('Exact three-gate conjunction',actual['technicallyEligible'] is False and [r['status'] for r in actual['criteria']]==['fail','fail','pass'])
        missing=page.evaluate(evaluate,[DERIVE,{}])
        check('Missing snapshot never asserts permission or metrics',missing['technicallyEligible'] is None and all(r['status']=='unknown' for r in missing['criteria']) and all(r['improvement'] is None for r in missing['comparison']) and not missing['eventsAvailable'])
        copy=json.loads(json.dumps(SNAPSHOT))
        copy['monitoring'].update(new_dataset=True,new_calendar_days=365,condition_met=True)
        eligible=page.evaluate(evaluate,[DERIVE,copy])
        check('Threshold pass is technical eligibility only',eligible['technicallyEligible'] is True and all(r['status']=='pass' for r in eligible['criteria']) and 'não inicia' in ' '.join(eligible['reasons']))
        copy=json.loads(json.dumps(SNAPSHOT));copy['drift']=[r for r in copy['drift'] if r['window_start']!='2026-10-01']
        gap=page.evaluate(evaluate,[DERIVE,copy])
        check('Nonconsecutive PSI months fail gate',gap['criteria'][2]['status']=='fail')
        copy=json.loads(json.dumps(SNAPSHOT));copy['monitoring']['condition_met']=True
        mismatch=page.evaluate(evaluate,[DERIVE,copy])
        check('Inconsistent exported decision cannot authorize',mismatch['technicallyEligible'] is None and not mismatch['consistent'])
        copy=json.loads(json.dumps(SNAPSHOT));copy['active_version']='999'
        unmatched=page.evaluate(evaluate,[DERIVE,copy])
        check('Unmatched active version prevents metric attribution',unmatched['identity'] is None and all(r['improvement'] is None for r in unmatched['comparison']))
        copy=json.loads(json.dumps(SNAPSHOT))
        for source in ('metrics','experiments'):
            next(r for r in copy[source] if r['model']=='persistencia' and r['phase']=='development')['mae']=0
        zero=page.evaluate(evaluate,[DERIVE,copy])
        check('Zero baseline denominator returns unavailable',zero['comparison'][0]['improvement'] is None)

        if out:
            out.mkdir(parents=True,exist_ok=True)
            page.evaluate('window.scrollTo(0,0)')
            page.screenshot(path=str(out/'mlops-v1.3-desktop.png'))
        before=page.locator('#retrainEligibility').inner_text()
        names=page.locator('#reservoir option').all_text_contents()
        other=next(n for n in names if n!='Sistema Cantareira')
        page.locator('#reservoir').select_option(label=other)
        check('MLOps audit scope not silently changed by filter',page.locator('#retrainEligibility').inner_text()==before)

        page.set_viewport_size({'width':390,'height':844})
        page.wait_for_timeout(500)
        check('Responsive page without viewport overflow',page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'))
        check('Four eligibility cards fit mobile width',page.locator('#retrainEligibility .ml-gate').evaluate_all('(cards)=>cards.every(c=>c.getBoundingClientRect().width<=innerWidth)'))
        if out:
            page.evaluate('window.scrollTo(0,0)')
            page.screenshot(path=str(out/'mlops-v1.3-mobile.png'))
        check('No uncaught JS or external requests during QA',not errors and not remotes)
        browser.close()
    print(f'{len(CHECKS)} verificações MLOps v1.3 aprovadas.',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path)
    main(parser.parse_args().out)
