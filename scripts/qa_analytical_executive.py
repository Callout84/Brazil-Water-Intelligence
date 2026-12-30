"""Focused v1.3 executive/forecast browser acceptance.

Real Gold facts and MLOps exports are used first. A temporary, isolated QA
fixture tests zero/missing denominators and multiple targets; fixture values
are never written to the project's data, HTML, or model.
"""
from pathlib import Path
import argparse, calendar, csv, datetime as dt, hashlib, json, math, os, re, tempfile
from playwright.sync_api import sync_playwright
from qa_dashboard import ROOT, LAUNCH, setup, choose, click

checks=[]
def check(name, passed, detail=None):
    checks.append({'name':name,'pass':bool(passed),'detail':detail})
    print(('PASS ' if passed else 'FAIL ')+name+' '+str(detail or '')[:200],flush=True)
def close_enough(a,b,tol=.011):
    return a is not None and math.isclose(a,b,rel_tol=0,abs_tol=tol)
def br(d):return dt.date.fromisoformat(d).strftime('%d/%m/%Y')
def sample_ref(date,span):
    d=dt.date.fromisoformat(date)
    if span=='12m':
        year=d.year-1
        return d.replace(year=year,day=min(d.day,calendar.monthrange(year,d.month)[1])).isoformat()
    return (d-dt.timedelta(days=int(span))).isoformat()
def number(txt):
    match=re.search(r'[+-]?\d[\d.,]*',txt)
    if not match:return None
    return float(match.group().replace('.','').replace(',','.'))
def card(pg,span):
    return pg.locator(f'#deltaCards [data-span="{span}"]')
def field(pg,span,key):
    return number(card(pg,span).locator(f'[data-field="{key}"]').inner_text())
def assert_quiet(err,net,console):
    expected={
        'THREE.WebGLRenderer: A WebGL context could not be created. Reason:  disabled by enterprise policy or commandline switch',
        'THREE.WebGLRenderer: A WebGL context could not be created. Reason:  Failed to create a WebGL2 context.',
        'THREE.WebGLRenderer: Error creating WebGL context.',
    }
    unexpected=[m for m in console if m not in expected]
    check('Sem erros inesperados nem rede externa',not err and not net and not unexpected,{'errors':err,'network':net,'unexpected':unexpected})
def choose_date(pg,date):
    choose(pg,'#date',date)
    pg.wait_for_function("(d)=>aquaNexus.snapshot().state.date===d",arg=date)
def forecast_data(pg):
    pg.wait_for_function("document.querySelector('#forecastPlot')._fullLayout!==undefined")
    return pg.evaluate("""() => {
      const e=document.querySelector('#forecastPlot'),a=e._fullLayout.xaxis;
      return {traces:e.data.map(t=>({name:t.name,type:t.type,mode:t.mode,x:t.x,y:t.y,hovertemplate:t.hovertemplate,customdata:t.customdata})),axis:{type:a.type,tickvals:a.tickvals,ticktext:a.ticktext},displayedTicks:[...e.querySelectorAll('.xtick text')].map(x=>x.textContent),legend:[...e.querySelectorAll('.legendtext')].map(x=>x.textContent)};
    }""")
def run(path):
    raw=path.read_bytes();sha=hashlib.sha256(raw).hexdigest()
    rows=list(csv.DictReader((ROOT/'data/gold/observations.csv').open(encoding='utf-8-sig')))
    lookup={(r['date'],r['reservoir']):r for r in rows}
    ml=json.loads((ROOT/'data/gold/mlops.json').read_text())
    default_date=max(r['date'] for r in rows);default_name='Sistema Cantareira'
    exe=os.environ.get('CHROMIUM')
    with sync_playwright() as p:
        launch_args=LAUNCH+['--disable-webgl']+(['--single-process'] if exe else [])
        b=p.chromium.launch(executable_path=exe,args=launch_args,headless=True)
        browser_version=b.version
        ctx,pg,err,net,con=setup(b,path,1280,720,False,True)
        # Compare each rendered field to independent CSV arithmetic.
        for name in sorted({r['reservoir'] for r in rows}):
            choose(pg,'#reservoir',name)
            for span in ('7','30','12m'):
                old_date=sample_ref(default_date,span)
                a=lookup[(default_date,name)];prev=lookup[(old_date,name)]
                pp=float(a['volume_pct'])-float(prev['volume_pct']);hm3=float(a['volume_hm3'])-float(prev['volume_hm3']);rel=100*pp/float(prev['volume_pct'])
                actual=[field(pg,span,k) for k in ('pp','hm3','relative')]
                check(f'Valores 7/30/12m {name} {span}',all(close_enough(x,y) for x,y in zip(actual,[pp,hm3,rel])) and br(old_date) in card(pg,span).inner_text(),{'actual':actual,'expected':[pp,hm3,rel],'old_date':old_date})
        choose(pg,'#reservoir',default_name)
        # Historical same-month context only from prior years (not a climate model).
        hist=[float(r['volume_pct']) for r in rows if r['reservoir']==default_name and r['date'][5:7]==default_date[5:7] and r['date'][:4]<default_date[:4] and r['volume_pct']]
        at=pg.locator('#attentionList').inner_text()
        expected=f'{sum(hist)/len(hist):.2f}'.replace('.',',')+'%'
        check('Sazonalidade histórica: mês e anos anteriores corretos',expected in at and f'{len(hist)} registros' in at,{'expected':expected,'n':len(hist),'text':at})
        check('Ponto de atenção descritivo e data histórica',('Tendência 30 dias' in at and 'Faixa indicativa' in at and 'anos anteriores' in at),at)
        plot=pg.evaluate("document.querySelector('#volumePlot').data.map(t=>({name:t.name,last:t.y.at(-1),y:t.y}))")
        trend=next(t for t in plot if t['name']=='Média móvel 30 dias')
        gold_last=[float(r['volume_pct']) for r in rows if r['reservoir']==default_name][-30:]
        check('Média móvel 30 observações consecutivas',close_enough(trend['last'],sum(gold_last)/30,1e-6) and all(x is None for x in trend['y'][:29]),{'expected':sum(gold_last)/30,'last':trend['last']})
        # Narrow recorte still can cite exact earlier baseline, explicitly explained.
        choose(pg,'#start',default_date)
        check('Referência anterior ao recorte usa base completa explicitada',br(sample_ref(default_date,'7')) in card(pg,'7').inner_text() and 'base completa' in pg.locator('.context-heading small').first.inner_text())
        click(pg,'#reset')
        choose_date(pg,'2024-02-29')
        check('12 meses usa calendário, 29/02 → 28/02', '28/02/2023' in card(pg,'12m').inner_text())
        choose_date(pg,min(r['date'] for r in rows))
        check('Primeira data não inventa referência',all(field(pg,k,'pp') is None and field(pg,k,'hm3') is None and field(pg,k,'relative') is None for k in ('7','30','12m')),pg.locator('#deltaCards').inner_text())
        check('Sazonalidade sem históricos anteriores é indisponível','sem registros' in pg.locator('#attentionList').inner_text())
        click(pg,'#reset')
        # Single real predicted date: no microsecond/hour ticks or interpolated daily points.
        click(pg,'#nav [data-view="mlops"]')
        f=forecast_data(pg);fc=ml['forecast'][0];ex=ml['external_check'];target=fc['date']
        check('Previsão única é comparação de barras na mesma data-alvo',len(f['traces'])==2 and all(t['type']=='bar' and t['x']==[target] for t in f['traces']),f)
        check('Eixo único exibe só DD/MM/AAAA',f['axis']['type']=='category' and f['displayedTicks']==[br(target)] and f['axis']['ticktext']==[br(target)],f['axis'])
        check('Previsão e checagem externa valores/legendas distintas',close_enough(f['traces'][0]['y'][0],fc['volume_pct'],1e-8) and close_enough(f['traces'][1]['y'][0],ex['actual_pct'],1e-8) and 'Checagem externa pós-corte' in f['legend'],f['traces'])
        check('Tooltip em português e alvo/origem dd/mm',all('Alvo:' in t['hovertemplate'] for t in f['traces']) and f['traces'][0]['customdata'][0][2]==br(fc['origin']),f['traces'][0]['customdata'])
        # Interact with the rendered bar, not only its configuration.
        bar=pg.locator('#forecastPlot .barlayer .point path').first
        bar.scroll_into_view_if_needed();bb=bar.bounding_box()
        pg.mouse.move(bb['x']+bb['width']/2,bb['y']+bb['height']/2)
        pg.wait_for_selector('#forecastPlot .hoverlayer .hovertext',timeout=10000)
        tip=pg.locator('#forecastPlot .hoverlayer .hovertext').text_content()
        check('Tooltip efetivo do Plotly com data, previsão e origem em português',br(target) in tip and br(fc['origin']) in tip and 'Previsto' in tip and '62,75%' in tip,tip)

        check('D+7 e checagem retrospectiva claramente documentados','Horizonte fixo D+7' in pg.locator('#forecastStatus').inner_text() and br(fc['origin']) in pg.locator('#forecastStatus').inner_text() and 'CHECAGEM RETROSPECTIVA EXTERNA' in pg.locator('#externalCheck').inner_text() and 'não incluída' in pg.locator('#externalCheck').inner_text())
        choose(pg,'#reservoir','Atibainha')
        check('Reservatório individual não recebe modelo do sistema',pg.evaluate("document.querySelector('#forecastPlot').data.length") == 0 and 'Nenhuma previsão disponível' in pg.locator('#forecastStatus').inner_text() and pg.locator('#externalCheck').inner_text()=='')
        pg.mouse.move(5,5)  # dismiss transient Plotly tooltip before resizing.
        click(pg,'#nav [data-view="executive"]')
        pg.set_viewport_size({'width':390,'height':844})
        # Plotly's responsive resize is asynchronously debounced.
        try:pg.wait_for_function('document.documentElement.scrollWidth<=innerWidth+2',timeout=5000)
        except Exception:pass
        pg.wait_for_timeout(250)
        size=pg.evaluate("({w:innerWidth,doc:document.documentElement.scrollWidth,cards:[...document.querySelectorAll('.delta-card')].map(x=>[x.clientWidth,x.scrollWidth])})")
        check('Novos KPIs responsivos 390px sem overflow',size['doc']<=size['w']+2 and all(b<=a+2 for a,b in size['cards']),size)
        assert_quiet(err,net,con);b.close()
        # QA-only fixture containing artificial predictions and malformed/missing input.
        # File is temporary and never modifies the real data, final HTML or model.
        text=raw.decode();pattern=r'(<script id="payload" type="application/json">)(.*?)(</script>)'
        m=re.search(pattern,text,flags=re.S);assert m
        fixture=json.loads(m.group(2))
        for r in fixture['observations']:
            if r['reservoir']==default_name:
                if r['date']==sample_ref(default_date,'7'):r['volume_pct']=0;r['volume_hm3']=0
                if r['date'] in (sample_ref(default_date,'30'),'2026-11-29'):r['volume_pct']=None;r['volume_hm3']=None
        fixture['mlops']['forecast'] += [
            {'reservoir':default_name,'date':'2026-11-20','origin':'2026-11-13','volume_pct':55.25,'version':'qa-fixture'},
            {'reservoir':default_name,'date':'2026-12-14','origin':'2026-12-07','volume_pct':65.25,'version':'qa-fixture'},
        ]
        # Ensure a forecast with missing actual is not replaced by zero.
        with tempfile.TemporaryDirectory(prefix='aqua-analytics-fixture-') as tmp:
            test_path=Path(tmp)/'fixture.html'
            test_path.write_text(text[:m.start(2)]+json.dumps(fixture,separators=(',',':'),ensure_ascii=False).replace('<','\\u003c')+text[m.end(2):],encoding='utf-8')
            b=p.chromium.launch(executable_path=exe,args=launch_args,headless=True)
            ctx,pg,err,net,con=setup(b,test_path,1280,720,False,True)
            check('Fixture: denominador zero impede somente divisão relativa',field(pg,'7','relative') is None and close_enough(field(pg,'7','pp'),float(lookup[(default_date,default_name)]['volume_pct'])) and close_enough(field(pg,'7','hm3'),float(lookup[(default_date,default_name)]['volume_hm3'])),card(pg,'7').inner_text())
            check('Fixture: dado ausente mantém p.p., hm³ e relativo indisponíveis',all(field(pg,'30',k) is None for k in ('pp','hm3','relative')),card(pg,'30').inner_text())
            choose_date(pg,'2026-11-29')
            check('Fixture: data selecionada sem percentual não cria movimento analítico',all(field(pg,s,k) is None for s in ('7','30','12m') for k in ('pp','hm3','relative')) and 'ausente' in pg.locator('#attentionList').inner_text(),pg.locator('#attentionList').inner_text())
            choose_date(pg,default_date);click(pg,'#nav [data-view="mlops"]')
            f=forecast_data(pg);expected=['2026-11-20','2026-12-07','2026-12-14']
            check('Fixture: múltiplos alvos, eixo cronológico, datas reais sem horas',f['axis']['type']=='date' and f['axis']['tickvals']==expected and f['axis']['ticktext']==[br(x) for x in expected],f['axis'])
            check('Fixture: três séries sem interpolação; observação Gold e externa separadas',len(f['traces'])==3 and f['traces'][0]['x']==expected and all(t['mode']=='markers' for t in f['traces']) and f['traces'][1]['x']==[expected[0]] and f['traces'][2]['x']==[expected[1]],f['traces'])
            check('Fixture: alvo sem observação não recebe valor zero',expected[2] not in f['traces'][1]['x'] and expected[2] not in f['traces'][2]['x'])
            assert_quiet(err,net,con);b.close()
    assert hashlib.sha256(path.read_bytes()).hexdigest()==sha
    result={'html_sha256':sha,'chromium':browser_version,'total':len(checks),'passed':sum(c['pass'] for c in checks),'fixture_note':'Synthetic edge cases in a temporary browser fixture only; no edits to released HTML or data. WebGL disabled in this focused analytical test; separate full browser QA covers the real 3D scene.','checks':checks}
    (ROOT/'docs/qa_analytical_executive.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print(f"TOTAL {result['passed']}/{result['total']}",flush=True)
    assert result['passed']==result['total']
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--html',type=Path,default=ROOT/'index.html');args=parser.parse_args();run(args.html.resolve())
