"""Independent browser acceptance of the portable HTML, derived from actual Gold data."""
from pathlib import Path
import argparse, csv, io, json, os, hashlib, re, math, shutil, traceback, time
from PIL import Image, ImageChops
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
LAUNCH=['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-gpu-sandbox']
checks=[]
def check(name,result,detail=None):
    checks.append({'name':name,'pass':bool(result),'detail':detail}); print(('PASS' if result else 'FAIL')+' '+name+' '+str(detail or '')[:200],flush=True)
    return bool(result)
def setup(browser,path,w,h,mobile=False,reduced=False):
    ctx=browser.new_context(viewport={'width':w,'height':h},device_scale_factor=1,accept_downloads=True,locale='pt-BR',has_touch=mobile,is_mobile=mobile,reduced_motion='reduce' if reduced else 'no-preference')
    pg=ctx.new_page(); errors=[]; remote=[]; console=[]
    ctx.route('**/*',lambda route:(remote.append(route.request.url),route.abort())[-1] if urlsplit(route.request.url).scheme in ('http','https') else route.continue_())
    pg.on('pageerror',lambda ex:errors.append(str(ex)))
    pg.on('console',lambda msg:console.append(msg.text) if msg.type=='error' else None)
    pg.goto(path.as_uri(),wait_until='load',timeout=120000)
    pg.wait_for_selector('#kpiVolume',state='visible',timeout=60000)
    pg.wait_for_function('window.aquaNexus && document.querySelector("#volumePlot").data',timeout=60000)
    pg.wait_for_timeout(500)
    if not pg.locator('#fallback').is_visible():
        pg.wait_for_function('aquaNexus.snapshot().scene?.drawCalls>0',timeout=60000)
    return ctx,pg,errors,remote,console

def num(s):
    m=re.search(r'-?\d[\d.,]*',s)
    if not m: return None
    t=m.group();return float(t.replace('.','').replace(',','.')) if ',' in t else float(t)

def choose(pg,s,value):
    el=pg.locator(s);tag=el.evaluate('(e)=>e.tagName')
    if tag=='SELECT':el.select_option(str(value))
    else:el.fill(str(value));el.dispatch_event('change')
    pg.wait_for_timeout(300)

def download(pg,s):
    with pg.expect_download(timeout=25000) as got:pg.locator(s).click()
    p=Path(got.value.path());return got.value.suggested_filename,p.read_bytes()

def click(pg,s,wait=180):
    pg.locator(s).click(timeout=10000);pg.wait_for_timeout(wait)

def inspect(pg):return pg.evaluate('''() => ({width:innerWidth,scrollWidth:document.documentElement.scrollWidth, height:innerHeight, title:document.title, canvas:Array.from(document.querySelectorAll('#sceneContainer canvas')).map(c=>({w:c.width,h:c.height})), plots:document.querySelectorAll('.js-plotly-plot').length})''')

def run_fallback(p,path,bin):
    browser=p.chromium.launch(executable_path=bin,args=LAUNCH+['--disable-webgl']+(['--single-process'] if bin else []),headless=True)
    c,pg,err,net,con=setup(browser,path,1280,720,False,True)
    check('Fallback 2D sem WebGL real',pg.locator('#fallback').is_visible() and not pg.evaluate('aquaNexus.snapshot().webgl'))
    check('Fallback mantém KPIs',pg.locator('#kpiVolume').inner_text()!='—')
    pg.locator('#fallbackCards [data-lake="Atibainha"]').click()
    check('Seleção funcional mesmo sem WebGL',pg.evaluate('aquaNexus.snapshot().state.reservoir')=='Atibainha')
    expected_context_errors={
        'THREE.WebGLRenderer: A WebGL context could not be created. Reason:  disabled by enterprise policy or commandline switch',
        'THREE.WebGLRenderer: A WebGL context could not be created. Reason:  Failed to create a WebGL2 context.',
        'THREE.WebGLRenderer: Error creating WebGL context.'}
    unexpected_console=[m for m in con if m not in expected_context_errors]
    check('Fallback sem exceções/rede; falha WebGL esperada tratada',not err and not net and not unexpected_console,{'errors':err,'remote':net,'console':con,'unexpected':unexpected_console})
    browser.close()

def main(path,out):
    out.mkdir(parents=True,exist_ok=True)
    rows=list(csv.DictReader((ROOT/'data/gold/observations.csv').open(encoding='utf-8-sig')))
    lookup={(r['date'],r['reservoir']):r for r in rows}
    with sync_playwright() as p:
        bin=os.environ.get('CHROMIUM') or None
        browser=p.chromium.launch(executable_path=bin,args=LAUNCH+(['--single-process'] if bin else []),headless=True)
        version=browser.version
        ctx,pg,errors,remote,console=setup(browser,path,1920,1080)
        check('HTML título AQUA NEXUS',bool(re.search('aqua|water',pg.title(),re.I)),pg.title())
        check('Página offline com bibliotecas',pg.evaluate('typeof THREE !== "undefined" && typeof Plotly !== "undefined"'))
        check('Cenário 3D renderizado','canvas' in inspect(pg) and bool(inspect(pg)['canvas']),inspect(pg))
        check('Gráficos Plotly presentes',inspect(pg)['plots']>0,inspect(pg)['plots'])
        perf=pg.evaluate('''async () => {let times=[];let start=performance.now();for(let n=0;n<20;n++)await new Promise(r=>requestAnimationFrame(t=>{times.push(t);r()}));return {n:times.length,elapsed_ms:performance.now()-start,mean_frame_ms:(times.at(-1)-times[0])/(times.length-1),heap:performance.memory?performance.memory.usedJSHeapSize:null}}''')
        check('Medição indicativa de desempenho e memória Chromium software',perf['n']==20 and perf['elapsed_ms']>0,perf)
        check('Sem transbordamento horizontal desktop',inspect(pg)['scrollWidth']<=1921,inspect(pg)['scrollWidth'])
        pg.screenshot(path=str(out/'qa_desktop.png'),full_page=False)
        initial=pg.evaluate('aquaNexus.snapshot().scene')
        check('Geometria da instalação conceitual efetivamente renderizada',initial['sceneKind']=='generic-conceptual-hydraulic-facility' and initial['treeCount']>0 and initial['triangles']>0 and initial['drawCalls']>0,initial)
        check('Iluminação/sombras ativas qualidade média',initial['shadowEnabled'] and initial['quality']=='medium',initial)
        check('Animação hidráulica ilustrativa está habilitada',initial['flowIllustrative'] and initial['visibleCascadeCount']>0,initial)
        # The camera is fixed; compare real canvas captures rather than generated images.
        rect=pg.locator('canvas.webgl').bounding_box();crop=(int(rect['x']),int(rect['y']),int(rect['x']+rect['width']),int(rect['y']+rect['height']))
        cdp=ctx.new_cdp_session(pg)
        import base64
        a=base64.b64decode(cdp.send('Page.captureScreenshot',{'format':'png','fromSurface':True})['data'])
        before=pg.evaluate('aquaNexus.snapshot().scene')
        t=time.perf_counter();pg.wait_for_timeout(1800)
        b=base64.b64decode(cdp.send('Page.captureScreenshot',{'format':'png','fromSurface':True})['data'])
        after=pg.evaluate('aquaNexus.snapshot().scene');elapsed=time.perf_counter()-t
        im1=Image.open(io.BytesIO(a)).convert('RGB').crop(crop);im2=Image.open(io.BytesIO(b)).convert('RGB').crop(crop)
        diff=ImageChops.difference(im1,im2).convert('L')
        changed=sum(diff.histogram()[2:]);pixels=im1.width*im1.height
        check('Ondas/vertedouro animados: pixels reais variam com câmera fixa',changed>pixels*.001 and before['camera']==after['camera'] and before['waterHeight']==after['waterHeight'],{'changed_pixels':changed,'pixels':pixels,'ratio':changed/pixels})
        check('Tempo de animação e quadros 3D realmente avançam',after['animationTime']>before['animationTime'] and after['cascadeTime']>before['cascadeTime'] and after['renderedFrames']>before['renderedFrames'],{'before':before,'after':after,'wall_seconds':elapsed,'indicative_rendered_fps':(after['renderedFrames']-before['renderedFrames'])/elapsed})
        check('Renderização de água não altera dado do KPI',before['volumePct']==after['volumePct']==initial['volumePct'])
        # Isolate surface movement: no animated cascade can satisfy this check.
        click(pg,'#spillwayToggle')
        before=pg.evaluate('aquaNexus.snapshot().scene')
        a=base64.b64decode(cdp.send('Page.captureScreenshot',{'format':'png','fromSurface':True})['data'])
        pg.wait_for_timeout(1200)
        b=base64.b64decode(cdp.send('Page.captureScreenshot',{'format':'png','fromSurface':True})['data'])
        after=pg.evaluate('aquaNexus.snapshot().scene')
        surface_diff=ImageChops.difference(Image.open(io.BytesIO(a)).convert('RGB').crop(crop),Image.open(io.BytesIO(b)).convert('RGB').crop(crop)).convert('L')
        changed=sum(surface_diff.histogram()[3:])
        check('Superfície muda mesmo sem cascatas, câmera e dados fixos',changed>pixels*.003 and before['visibleCascadeCount']==after['visibleCascadeCount']==0 and before['camera']==after['camera'] and before['volumePct']==after['volumePct'],{'changed_pixels':changed,'ratio':changed/pixels})
        click(pg,'#spillwayToggle')
        click(pg,'#waterMotionToggle')
        before=pg.evaluate('aquaNexus.snapshot().scene')
        pg.wait_for_timeout(800)
        after=pg.evaluate('aquaNexus.snapshot().scene')
        check('Pausar água congela relógio visual',not after['motionEnabled'] and before['animationTime']==after['animationTime'] and before['cascadeTime']==after['cascadeTime'])
        click(pg,'#waterMotionToggle')
        pg.wait_for_function('(t) => { const s=aquaNexus.snapshot().scene; return s.motionEnabled && s.animationTime>t; }',arg=after['animationTime'],timeout=60000)
        resumed=pg.evaluate('aquaNexus.snapshot().scene')
        check('Animar água retoma movimento sem mudar KPI',resumed['motionEnabled'] and resumed['animationTime']>after['animationTime'] and resumed['volumePct']==after['volumePct'])
        # Motion has been validated on the animated scene. Freeze waves for deterministic interaction checks.
        pg.emulate_media(reduced_motion='reduce')
        pg.wait_for_function('!aquaNexus.snapshot().scene.motionEnabled',timeout=60000)
        check('Movimento reduzido pausa automaticamente',not pg.evaluate('aquaNexus.snapshot().scene')['motionEnabled'])
        click(pg,'#waterMotionToggle')
        pg.wait_for_timeout(800)
        check('Usuário pode ativar água voluntariamente em movimento reduzido',pg.evaluate('aquaNexus.snapshot().scene')['motionEnabled'])
        click(pg,'#waterMotionToggle')
        choose(pg,'#quality','low')
        low=pg.evaluate('aquaNexus.snapshot().scene');check('Qualidade baixa reduz sombras',low['quality']=='low' and not low['shadowEnabled'],low)
        choose(pg,'#quality','high')
        high=pg.evaluate('aquaNexus.snapshot().scene');check('Qualidade alta restaura sombras',high['quality']=='high' and high['shadowEnabled'],high)
        choose(pg,'#quality','low')
        click(pg,'#spillwayToggle')
        off=pg.evaluate('aquaNexus.snapshot().scene')
        check('Desligar fluxo ilustrativo oculta cascatas sem alterar o dado',not off['flowIllustrative'] and off['visibleCascadeCount']==0 and off['volumePct']==initial['volumePct'],off)
        check('Fluxo desativado identificado no controle',pg.locator('#spillwayToggle').get_attribute('aria-pressed')=='false')
        pg.screenshot(path=str(out/'qa_flow_disabled.png'),full_page=False)
        click(pg,'#spillwayToggle')
        restored=pg.evaluate('aquaNexus.snapshot().scene')
        check('Religar fluxo visual restaura cascatas',restored['flowIllustrative'] and restored['visibleCascadeCount']==initial['visibleCascadeCount'],restored)
        # Pointer drag and mouse wheel alter the camera, never values.
        click(pg,'#iso');box=pg.locator('canvas.webgl').bounding_box()
        x,y=box['x']+.55*box['width'],box['y']+.45*box['height']
        cam0=pg.evaluate('aquaNexus.snapshot().scene.camera')
        pg.mouse.move(x,y);pg.mouse.down();pg.mouse.move(x+60,y+25,steps=4);pg.mouse.up()
        cam1=pg.evaluate('aquaNexus.snapshot().scene.camera')
        check('Orbitar com mouse altera azimute/elevação',cam0['azimuth']!=cam1['azimuth'] and cam0['elevation']!=cam1['elevation'],{'before':cam0,'after':cam1})
        pg.mouse.move(x,y);pg.mouse.wheel(0,-200);pg.wait_for_timeout(300)
        cam2=pg.evaluate('aquaNexus.snapshot().scene.camera')
        check('Zoom pela roda aproxima a câmera',cam2['distance']<cam1['distance'],{'before':cam1,'after':cam2})
        for feature in ['reservatorio','barragem','jusante']:
            click(pg,f'[data-feature="{feature}"]')
            check('Seleção de estrutura '+feature,feature[:5].casefold() in pg.locator('#sceneDescription').inner_text().casefold().replace('ó','o'),pg.locator('#sceneDescription').inner_text())
        click(pg,'#iso')
        click(pg,'#fullscreen')
        check('Tela cheia real',pg.evaluate('!!document.fullscreenElement'))
        click(pg,'#fullscreen')
        check('Saída da tela cheia real',not pg.evaluate('!!document.fullscreenElement'))
        
        options=pg.locator('#reservoir option').evaluate_all('(os)=>os.map(o=>({value:o.value,label:o.textContent.trim()}))')
        check('Filtro oferece todos os quatro reservatórios e sistema',len(options)>=5,options)
        observed_count=0
        for opt in options:
            match=next((k for k in {r['reservoir'] for r in rows} if k==opt['value'] or k==opt['label'] or (k.casefold() in opt['label'].casefold() and len(k)>4)),None)
            if not match:continue
            valid=[r for r in rows if r['reservoir']==match and r['volume_pct'] not in ('',None,'NaN','nan')]
            if not valid:continue
            choose(pg,'#reservoir',opt['value'])
            d=valid[-50]['date'] if len(valid)>50 else valid[-1]['date']
            # Ensure date falls inside available range selected in the current view.
            if pg.locator('#start').input_value()!=valid[0]['date']:choose(pg,'#start',valid[0]['date'])
            if pg.locator('#end').input_value()!=valid[-1]['date']:choose(pg,'#end',valid[-1]['date'])
            choose(pg,'#date',d)
            text=pg.locator('#kpiVolume').inner_text(); value=num(text); expect=float(lookup[(d,match)]['volume_pct'])
            check('KPI volume real '+match,value is not None and abs(value-expect)<=0.11,{'date':d,'ui':text,'expected':expect})
            snap=pg.evaluate('aquaNexus.snapshot()')
            check('Data/filtro sincronizado '+match, snap['state']['date']==d and snap['state']['reservoir']==match,{'date':snap['state']['date'],'reservoir':snap['state']['reservoir']})
            if snap['scene']:
                sc=snap['scene'];v=min(100,max(0,expect));target=.35+5.15*v/100
                check('Volume da maquete '+match,abs(sc['volumePct']-expect)<1e-7 and sc['selected']==match,{'pct':sc['volumePct'],'expected':expect})
                check('Alvo geométrico normalizado '+match,abs(sc['waterTarget']-target)<1e-7,{'target':sc['waterTarget'],'expected':target})
                check('Altura geométrica real e visibilidade '+match,abs(sc['waterHeight']-target)<1e-7 and sc['waterVisible']==(v>0),sc['waterHeight'])
                check('Leitura visível da maquete '+match,abs(num(pg.locator('#sceneLevel').inner_text())-expect)<=.11 and pg.locator('#sceneName').inner_text()==match and pg.locator('#sceneDate').inner_text()==('/'.join(d.split('-')[::-1])))
            for fld,eid in [('volume_hm3','kpiHm3'),('cota_m','kpiCota'),('afluencia_m3s','kpiIn'),('defluencia_m3s','kpiOut')]:
                source=lookup[(d,match)][fld];shown=pg.locator('#'+eid).inner_text()
                check('KPI '+fld+' '+match,abs(num(shown)-float(source))<=.011 if source not in ('','NaN','nan',None) else shown=='—',{'value':shown,'expected':source})
            observed_count+=1
        check('Reconciliação dinâmica de pelo menos quatro séries',observed_count>=4,observed_count)
        # Actual downloads through the visible controls.
        try:
            n,b=download(pg,'#csv');decoded=b.decode('utf-8-sig');exported=list(csv.DictReader(io.StringIO(decoded)));ss=pg.evaluate('aquaNexus.snapshot().state');expected=[r for r in rows if r['reservoir']==ss['reservoir'] and ss['from']<=r['date']<=ss['to']];equiv=len(exported)==len(expected)
            nums={'volume_pct','volume_hm3','cota_m','afluencia_m3s','defluencia_m3s','capacity_hm3'}
            for a,b0 in zip(exported,expected):
                for k,val in a.items():
                    v=b0[k]
                    if k in nums and v not in ('','NaN','nan'):
                        equiv=equiv and bool(val) and abs(float(val)-float(v))<1e-8
                    else:equiv=equiv and val==v
            check('CSV exportado do navegador reconciliado com Gold',n.endswith('.csv') and equiv,{'name':n,'bytes':len(b),'rows':len(exported)})
        except Exception as ex:check('CSV exportado do navegador',False,str(ex))
        try:
            n,b=download(pg,'#plotPng');check('PNG Plotly válido',b.startswith(b'\x89PNG\r\n\x1a\n'),{'name':n,'bytes':len(b)})
        except Exception as ex:check('PNG Plotly válido',False,str(ex))
        try:
            n,b=download(pg,'#scenePng');img=Image.open(io.BytesIO(b));img.verify();check('PNG 3D real exportado válido',b.startswith(b'\x89PNG\r\n\x1a\n') and img.width>100 and img.height>100,{'name':n,'bytes':len(b),'size':img.size})
        except Exception as ex:check('PNG 3D',False,str(ex))
        # Date-range synchronization, start/end and manual scrub.
        choose(pg,'#start','2025-11-01');choose(pg,'#end','2025-11-30');choose(pg,'#date','2025-11-15')
        ss=pg.evaluate('aquaNexus.snapshot()');check('Recorte de datas inclusivo e sincronizado',ss['state']['date']=='2025-11-15' and len(ss['state']['rangeDates'])==30)
        pg.locator('#timelineRange').focus();pg.locator('#timelineRange').press('Home')
        check('Posicionamento manual na linha temporal',pg.locator('#date').input_value()=='2025-11-01')
        # Historical playback: user actions start and pause the timeline.
        click(pg,'#restart'); before=pg.locator('#date').input_value();click(pg,'#play',0);pg.wait_for_timeout(2500);during=pg.locator('#date').input_value();click(pg,'#play');after=pg.locator('#date').input_value();pg.wait_for_timeout(650);paused=pg.locator('#date').input_value()
        check('Reprodução avança data e pausa a linha do tempo',before!=during and after==paused,{'before':before,'during':during,'after':after,'paused':paused})
        for selector in ('#aerial','#iso','#focus','#zoomIn','#zoomOut','#mode2d'):
            try:
                before=pg.evaluate('aquaNexus.snapshot()');click(pg,selector);after=pg.evaluate('aquaNexus.snapshot()')
                if selector=='#mode2d':ok=after['state']['mode2d']
                elif selector=='#aerial':ok=after['scene']['camera']['elevation']>1.4
                elif selector=='#iso':ok=abs(after['scene']['camera']['elevation']-.60)<.1
                elif selector=='#focus':ok=after['scene']['camera']['distance']<before['scene']['camera']['distance']
                elif selector=='#zoomIn':ok=after['scene']['camera']['distance']<before['scene']['camera']['distance']
                else:ok=after['scene']['camera']['distance']>before['scene']['camera']['distance']
                check('Controle de cena '+selector,ok,after['scene']['camera'] if after['scene'] else None)
            except Exception as ex:check('Controle de cena '+selector,False,str(ex))
        check('Modo 2D ativo',pg.locator('#fallback').is_visible());pg.screenshot(path=str(out/'qa_2d.png'),full_page=False)
        check('Modo 2D mantém comparação dos quatro reservatórios',pg.locator('#fallbackCards button[data-lake]').count()==4)
        click(pg,'#mode2d');check('Retorno ao 3D',not pg.locator('#fallback').is_visible() and pg.locator('canvas.webgl').is_visible())
        click(pg,'#reset');check('Restaurar filtros',pg.locator('#start').input_value()==min(r['date'] for r in rows) and pg.locator('#end').input_value()==max(r['date'] for r in rows))
        
        for view in ('historical','mlops','governance'):
            try:
                click(pg,f'#nav [data-view="{view}"]');check('Aba acessível '+view,pg.locator('#'+view).is_visible() and pg.evaluate('aquaNexus.snapshot().state.view')==view)
                if view=='historical':
                    pg.wait_for_function('document.querySelector("#historyPlot").data?.length === 5')
                    check('Cinco traços de séries históricas com legenda',pg.locator('#historyPlot .legendtoggle').count()==5)
                    legend=pg.locator('#historyPlot .legendtoggle').first;legend.click()
                    pg.wait_for_timeout(500)
                    check('Legenda oculta série real',pg.evaluate('document.querySelector("#historyPlot").data[0].visible')=='legendonly')
                    legend.click();pg.wait_for_timeout(500)
                    check('Legenda restaura série real',pg.evaluate('document.querySelector("#historyPlot").data[0].visible') in (True,None))
                    check('Sistema não apresenta vazão agregada inventada','Sem vazão agregada' in pg.locator('#flowPlot').inner_text())
                    choose(pg,'#reservoir','Jaguari-Jacareí');check('Vazões individuais disponíveis',pg.evaluate('document.querySelector("#flowPlot").data.length')==2)
                    choose(pg,'#reservoir','Sistema Cantareira')
                    n,b=download(pg,'#historyPng');check('PNG histórico exportado',b.startswith(b'\x89PNG\r\n\x1a\n'))
                elif view=='mlops':
                    check('Snapshot da governança MLOps preservado','ridge' in pg.locator('#mlSummary').inner_text().casefold())
                    check('Previsão e checagem retrospectiva externa distintas',pg.evaluate('document.querySelector("#forecastPlot").data.length')==2 and 'CHECAGEM RETROSPECTIVA EXTERNA' in pg.locator('#externalCheck').inner_text())
                    choose(pg,'#reservoir','Jaguari-Jacareí')
                    check('Modelo não gera previsão individual inventada',pg.evaluate('document.querySelector("#forecastPlot").data.length')==0)
                    choose(pg,'#reservoir','Sistema Cantareira')
                else:
                    check('Governança explica que a geometria 3D não é real','não reproduz a geometria real' in pg.locator('#governance').inner_text())
                
                pg.screenshot(path=str(out/f'qa_{view}.png'),full_page=False)
            except Exception as e:check('Aba acessível '+view,False,str(e))
        check('Nenhuma requisição externa desktop',not remote,remote)
        check('Nenhum erro JavaScript desktop',not errors,errors)
        check('Nenhum erro console desktop',not console,console)
        browser.close()
        for w,h,mob in [(768,1024,False),(390,844,True),(1280,720,False)]:
            browser=p.chromium.launch(executable_path=bin,args=LAUNCH+(['--single-process'] if bin else []),headless=True)
            c,pg,err,net,con=setup(browser,path,w,h,mob,True); m=inspect(pg)
            check(f'Responsividade {w}×{h}',m['scrollWidth']<=w+2,m)
            pg.screenshot(path=str(out/f'qa_{w}.png'),full_page=False)
            check(f'Maquete visível {w}',bool(m['canvas']) and pg.evaluate('aquaNexus.snapshot().scene.drawCalls')>0,m)
            before=pg.evaluate('aquaNexus.snapshot().scene');pg.wait_for_timeout(650);after=pg.evaluate('aquaNexus.snapshot().scene')
            check(f'Movimento reduzido respeitado {w}',before['animationTime']==after['animationTime'] and before['cascadeTime']==after['cascadeTime'],{'before':before['animationTime'],'after':after['animationTime']})
            if mob:
                # Native touch click of a legend control; then verify selection and visible date.
                pg.locator('#sceneLegend [data-lake="Paiva Castro"]').tap()
                check('Seleção com toque mobile',pg.evaluate('aquaNexus.snapshot().state.reservoir')=='Paiva Castro' and pg.locator('#sceneName').inner_text()=='Paiva Castro')
            
            check(f'Sem erros e rede {w}',not err and not net and not con,{'errors':err,'remote':net,'console':con}); browser.close()
        run_fallback(p,path,bin)
    result={'html_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'chromium_version':version,'total':len(checks),'passed':sum(x['pass'] for x in checks),'checks':checks};(ROOT/'docs/qa_dashboard_independent.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n'); print('TOTAL',result['passed'],'/',result['total']);assert all(x['pass'] for x in checks)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--html',type=Path,default=ROOT/'dashboard/index.html');ap.add_argument('--output',type=Path,default=ROOT/'assets');ap.add_argument('--fallback-only',action='store_true');a=ap.parse_args()
    if not a.fallback_only:
        main(a.html.resolve(),a.output.resolve())
    else:
        with sync_playwright() as p:
            run_fallback(p,a.html.resolve(),os.environ.get('CHROMIUM') or None)
        r={'html_sha256':hashlib.sha256(a.html.read_bytes()).hexdigest(),'total':len(checks),'passed':sum(x['pass'] for x in checks),'checks':checks}
        (ROOT/'docs/qa_fallback_rerun.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
        assert all(x['pass'] for x in checks)
        print('FALLBACK TOTAL',r['passed'],'/',r['total'])
