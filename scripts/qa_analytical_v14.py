"""Independent v1.4 browser QA: PT-BR + additive scientific views.

The focused test disables WebGL so numerical/UI checks do not contend with
the full Living Water regression. No analytical source is modified.
"""
from pathlib import Path
import argparse,csv,datetime as dt,hashlib,json,math,os,re,tempfile
from playwright.sync_api import sync_playwright
from qa_dashboard import ROOT,LAUNCH,setup,choose,click,download

checks=[]
def check(name,passed,detail=None):
    checks.append({'name':name,'pass':bool(passed),'detail':detail})
    print(('PASS ' if passed else 'FAIL ')+name+' '+str(detail or '')[:220],flush=True)
def br(d):return dt.date.fromisoformat(d).strftime('%d/%m/%Y')
def close(a,b,tol=1e-7):return isinstance(a,(int,float)) and abs(a-b)<=tol
def number(s):
    m=re.search(r'[-+]?\d[\d.,]*',s)
    return float(m[0].replace('.','').replace(',','.')) if m else None
def locnum(v,p=1):return f'{v:,.{p}f}'.replace(',','|').replace('.',',').replace('|','.')
def plot(pg,ident):
    pg.wait_for_function("(id)=>document.getElementById(id)._fullLayout!==undefined",arg=ident)
    return pg.evaluate("""id=>{const e=document.getElementById(id);return{data:e.data.map(t=>({name:t.name,type:t.type,mode:t.mode,x:t.x,y:t.y,customdata:t.customdata,hovertemplate:t.hovertemplate})),axis:{type:e._fullLayout.xaxis.type,tickformat:e._fullLayout.xaxis.tickformat,ticktext:e._fullLayout.xaxis.ticktext},separators:e._fullLayout.separators,ticks:[...e.querySelectorAll('.xtick text')].map(x=>x.textContent),modebar:[...e.querySelectorAll('.modebar-btn')].map(x=>x.getAttribute('data-title'))}}""",ident)
def quiet(err,net,con):
    expected={'THREE.WebGLRenderer: A WebGL context could not be created. Reason:  disabled by enterprise policy or commandline switch','THREE.WebGLRenderer: A WebGL context could not be created. Reason:  Failed to create a WebGL2 context.','THREE.WebGLRenderer: Error creating WebGL context.'}
    unexpected=[m for m in con if m not in expected]
    check('Sem erros inesperados de JS/console nem rede externa',not err and not net and not unexpected,{'errors':err,'network':net,'unexpected':unexpected})
def main(path):
    original=path.read_bytes();sha=hashlib.sha256(original).hexdigest()
    obs=list(csv.DictReader((ROOT/'data/gold/observations.csv').open(encoding='utf-8-sig')))
    gate=json.loads((ROOT/'data/analytical_v14/meteorology_gate.json').read_text())
    eda=json.loads((ROOT/'data/analytical_v14/eda.json').read_text())
    exp=json.loads((ROOT/'data/experimental/v1.4/predictive_water.json').read_text())
    ml=json.loads((ROOT/'data/gold/mlops.json').read_text())
    exe=os.environ.get('CHROMIUM') or None
    args=LAUNCH+['--disable-webgl']+(['--single-process'] if exe else [])
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=exe,args=args,headless=True);version=b.version
        ctx,pg,err,net,con=setup(b,path,1280,720,False,True)
        check('Título v1.4 e seis módulos', 'v1.4' in pg.title() and pg.locator('#nav [data-view]').count()==6)
        dates=[r['date'] for r in obs]
        check('Datas nativas ISO e espelho brasileiro',pg.locator('#start').input_value()==min(dates) and pg.locator('#end').input_value()==max(dates) and pg.locator('#filterDatesPt').inner_text()==f'{br(min(dates))} a {br(max(dates))}',pg.locator('#filterDatesPt').inner_text())
        pp=plot(pg,'volumePlot')
        check('Eixo histórico localizado sem meses ingleses/horários',pp['axis']['tickformat']=='%d/%m/%Y' and all(re.fullmatch(r'\d{2}/\d{2}/\d{4}',x) for x in pp['ticks']),pp['ticks'])
        check('Plotly numérico e modo barra em português',pp['separators']==',.' and 'Baixar gráfico como PNG' in pp['modebar'] and 'Restaurar eixos' in pp['modebar'],pp['modebar'])
        choose(pg,'#reservoir','Atibainha')
        choose(pg,'#start','2026-11-01');choose(pg,'#end','2026-11-30')
        subset=[r for r in obs if r['reservoir']=='Atibainha' and '2026-11-01'<=r['date']<='2026-11-30']
        click(pg,'#nav [data-view="historical"]')
        check('Datas de tabela histórica em DD/MM/AAAA',pg.locator('#recentTable tbody tr').first.locator('td').first.inner_text()=='30/11/2026')
        flow=plot(pg,'flowPlot');check('Vazões com unidade e datas localizadas',len(flow['data'])==2 and all('m³/s' in r['hovertemplate'] for r in flow['data']) and flow['axis']['tickformat']=='%d/%m/%Y',flow['axis'])
        mp=plot(pg,'monthPlot');check('Meses do gráfico em português',mp['data'][0]['x']==['Jan','Fev','Mar','Abr','Mai','Jun','Jul','Ago','Set','Out','Nov','Dez'])
        click(pg,'#nav [data-view="reservoirs"]')
        check('Análise individual respeita reservatório e filtro',pg.locator('#individualTitle').inner_text()=='Atibainha' and '01/11/2026 a 30/11/2026' in pg.locator('#individualContext').inner_text())
        values=[float(r['volume_pct']) for r in subset if r['volume_pct']]
        volumes=[float(r['volume_hm3']) for r in subset if r['volume_hm3']]
        cards=pg.locator('#individualSummary .v14-kpi b').all_inner_texts()
        check('Médias históricas individualizadas, nunca zero imputado',abs(number(cards[0])-sum(values)/len(values))<=.011 and abs(number(cards[1])-sum(volumes)/len(volumes))<=.011,{'UI':cards,'n':len(values)})
        vp=plot(pg,'individualVolumePlot')
        check('Série absoluta em hm³ reconciliada no recorte',vp['data'][0]['x']==[r['date'] for r in subset] and all(close(x,y) for x,y in zip(vp['data'][0]['y'],volumes)) and 'hm³' in vp['data'][0]['hovertemplate'])
        sp=plot(pg,'individualSeasonPlot')
        check('Sazonalidade selecionada e ausências preservadas',sp['data'][0]['y'][:3]==[None,None,None] and close(sp['data'][0]['y'][3],sum(values)/len(values)) and sp['data'][0]['customdata'][3][1]==str(len(values)),sp['data'][0])
        # Actual mouse hover on the rendered Plotly bar; the overlay receives pointer events.
        bar=pg.locator('#individualSeasonPlot .barlayer .point path').last
        bar.scroll_into_view_if_needed();bb=bar.bounding_box();pg.mouse.move(bb['x']+bb['width']/2,bb['y']+bb['height']/2)
        pg.wait_for_function("document.querySelector('#individualSeasonPlot .hoverlayer')?.textContent.includes('Média:')",timeout=10000)
        tip=pg.locator('#individualSeasonPlot .hoverlayer').text_content()
        check('Tooltip real em português com percentual e amostra','Primavera' in tip and 'Média:' in tip and 'dias válidos' in tip and locnum(sum(values)/len(values),2)+'%' in tip,tip)
        pg.mouse.move(5,5)
        low=eda['reservoirs']['Atibainha']['low_reference']
        e=pg.locator('#individualEda').inner_text();nlow=sum(v<=low['threshold_pct'] for v in values)
        check('Percentil P10 descreve referência e não limiar operacional',locnum(low['threshold_pct'],2)+'%' in e and f'No recorte selecionado: {nlow} de {len(values)}' in e and 'não é limiar operacional' in e,e)
        click(pg,'#reservoirs details:has(#individualFlowAssociations) summary')
        assoc=eda['reservoirs']['Atibainha']['flow_associations']
        check('Associações hídricas reais e amostra reconciliadas',pg.locator('#individualFlowAssociations').is_visible() and pg.locator('#individualFlowAssociations tbody tr').count()==len(assoc) and all(str(r['lag_days']) in pg.locator('#individualFlowAssociations').text_content() for r in assoc))
        name,binary=download(pg,'#individualPng');check('Exportação PNG da análise individual',name.endswith('.png') and binary.startswith(b'\x89PNG\r\n\x1a\n'),{'bytes':len(binary),'name':name})
        candidate=next(r for r in exp['series'] if r['reservoir']=='Atibainha');cs=pg.locator('#candidateStatus').inner_text()
        check('Candidato individual não promovido; Ridge v2 preservado','Somente experimento' in cs and 'promoção bloqueada' in cs and 'Ridge v2 preservado' in cs and 'não é nova evidência independente' in cs,cs)
        check('Partições e métricas reais do candidato',pg.locator('#candidateWindows tbody tr').count()==len(candidate['windows']) and pg.locator('#candidateMetrics tbody tr').count()==len(candidate['metrics']))
        metrics_ui=pg.locator('#candidateMetrics tbody tr').all_inner_texts()
        check('Viés, MAE, RMSE e n da execução experimental',all(locnum(a['mae'],3) in ui and locnum(a['rmse'],3) in ui and locnum(a['bias'],3) in ui and locnum(a['n'],0) in ui for a,ui in zip(candidate['metrics'],metrics_ui)))
        back=plot(pg,'candidateBacktestPlot')
        expected=[r for r in candidate['holdout_predictions'] if '2026-11-01'<=r['target']<='2026-11-30']
        check('Reprodução histórica do candidato: alvos e observado separados',len(back['data'])==3 and all(t['x']==[r['target'] for r in expected] and t['mode']=='markers' for t in back['data']) and all(close(a,b[field]) for t,field in zip(back['data'],['actual_pct','forecast_pct','baseline_pct']) for a,b in zip(t['y'],expected)))
        check('Sem projeção futura ou bandas experimentais operacionais',all(d<=exp['data_end'] for t in back['data'] for d in t['x']) and 'não são intervalos operacionais' in pg.locator('#reservoirs .chartpanel').last.inner_text().lower())
        ci=pg.locator('#candidateIntervals tbody tr').all_inner_texts()
        check('Cobertura empírica e largura em p.p. corretas',len(ci)==len(candidate['intervals']) and all(locnum(100*r['coverage'],1)+'%' in x and locnum(r['width_mean'],3) in x for r,x in zip(candidate['intervals'],ci)),ci)
        click(pg,'#reservoirs details:has(#candidateIntervalGroups) summary')
        group_count=sum(len(r['by_season'])+len(r['by_drift']) for r in candidate['intervals'])
        check('Auditoria de incerteza por estação e distribuição',pg.locator('#candidateIntervalGroups').is_visible() and pg.locator('#candidateIntervalGroups tbody tr').count()==group_count)
        name,binary=download(pg,'#candidatePng');check('Exportação PNG da reprodução experimental',name.endswith('.png') and binary.startswith(b'\x89PNG\r\n\x1a\n'),{'bytes':len(binary),'name':name})
        choose(pg,'#reservoir','Sistema Cantareira')
        check('Sistema agregado não inventa associação de vazões','sem afluência/defluência' in pg.locator('#individualFlowAssociations').inner_text())
        choose(pg,'#start','2018-01-01');choose(pg,'#end','2018-01-31')
        check('Filtro fora do teste exclui previsões do gráfico',pg.evaluate("document.querySelector('#candidateBacktestPlot').data.length") == 0 and '0 alvos observados' in pg.locator('#candidateBacktestNote').inner_text())
        click(pg,'#reset')
        click(pg,'#nav [data-view="meteorology"]')
        check('Meteorologia bloqueada sem simular chuva',gate['status']=='blocked' and 'Integração bloqueada' in pg.locator('#meteoStatus').inner_text() and 'Estações admitidas: 0' in pg.locator('#meteoStatus').inner_text() and all(x=='—' for x in pg.locator('#meteoVariables .v14-kpi b').all_inner_texts()))
        check('Fontes oficiais e decisões de qualidade renderizadas',pg.locator('#meteoSources .meteo-source').count()==len(gate['sources']) and all(r['name'] in pg.locator('#meteoSources').inner_text() for r in gate['sources']) and not pg.locator('#meteorology .js-plotly-plot').count())
        check('Sem inferências ou correlações de precipitação indevidas','indisponível' in pg.locator('#meteoRelations').inner_text().lower() and 'Não são calculadas' in pg.locator('#meteoRelations').inner_text())
        click(pg,'#nav [data-view="mlops"]')
        ts=dt.datetime.fromisoformat(ml['last_updated']).astimezone(dt.timezone.utc)
        mltext=pg.locator('#mlSummary').inner_text()
        check('UTC explicitamente localizado no registro MLOps',ts.strftime('%d/%m/%Y') in mltext and ts.strftime('%H:%M:%S')+' UTC' in mltext and 'Ridge · v2' in mltext,mltext)
        check('Datas de execução e de promoção formatadas UTC',all(re.search(r'\d{2}/\d{2}/\d{4}.*\d{2}:\d{2}:\d{2} UTC',pg.locator('#'+name+' tbody tr').first.inner_text()) for name in ('trainTable','versionTable','promotionTable')))
        fp=plot(pg,'forecastPlot');check('D+7 único e checagem original preservados',fp['ticks']==['07/12/2026'] and len(fp['data'])==2 and 'CHECAGEM RETROSPECTIVA EXTERNA' in pg.locator('#externalCheck').inner_text())
        click(pg,'#nav [data-view="governance"]')
        gov=pg.locator('#analyticGovernance').inner_text();check('Governança separa hashes, meteorologia e candidatos',eda['source_sha256'] in gov and exp['dataset_sha256'] in gov and 'Bloqueado' in gov and 'Somente experimental' in gov)
        check('Limitação explícita dos calendários nativos','campos nativos de calendário' in pg.locator('#governance').inner_text())
        # New navigation and content remain responsive at mobile size.
        pg.set_viewport_size({'width':390,'height':844})
        for view in ('meteorology','reservoirs','governance'):
            click(pg,f'#nav [data-view="{view}"]')
            try:pg.wait_for_function('document.documentElement.scrollWidth<=innerWidth+2',timeout=5000)
            except Exception:pass
            size=pg.evaluate("({w:innerWidth,doc:document.documentElement.scrollWidth})")
            check('Novo painel responsivo 390px: '+view,size['doc']<=size['w']+2,size)
        quiet(err,net,con);b.close()
        # Missing optional snapshot fixture: no invented candidate or meteorological information.
        raw=original.decode();pattern=r'(<script id="payload-v14" type="application/json">)(.*?)(</script>)'
        m=re.search(pattern,raw,re.S);assert m
        with tempfile.TemporaryDirectory(prefix='aqua-v14-empty-') as td:
            fixture=Path(td)/'no-experiments.html';fixture.write_text(raw[:m.start(2)]+'{}'+raw[m.end(2):],encoding='utf-8')
            b=p.chromium.launch(executable_path=exe,args=args,headless=True);ctx,pg,err,net,con=setup(b,fixture,1280,720,False,True)
            click(pg,'#nav [data-view="reservoirs"]')
            check('Sem exportação opcional, observado mantido e candidato ausente',len(plot(pg,'individualVolumePlot')['data'])==1 and 'Experimento indisponível' in pg.locator('#candidateStatus').inner_text() and pg.evaluate("document.querySelector('#candidateBacktestPlot').data.length")==0)
            click(pg,'#nav [data-view="meteorology"]')
            check('Sem exportação meteorológica, indisponibilidade explícita','Auditoria meteorológica indisponível' in pg.locator('#meteoStatus').inner_text() and all(x=='—' for x in pg.locator('#meteoVariables .v14-kpi b').all_inner_texts()))
            quiet(err,net,con);b.close()
    assert hashlib.sha256(path.read_bytes()).hexdigest()==sha
    report={'html_sha256':sha,'chromium':version,'total':len(checks),'passed':sum(c['pass'] for c in checks),'scope':'Chromium headless; WebGL disabled for focused analytics; full Living Water/WebGL QA separate. Fixture optional payload empty in temp file only.','checks':checks}
    (ROOT/'docs/qa_analytical_v14.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(f"TOTAL {report['passed']}/{report['total']}",flush=True);assert report['passed']==report['total']
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--html',type=Path,default=ROOT/'index.html');a=ap.parse_args();main(a.html.resolve())
