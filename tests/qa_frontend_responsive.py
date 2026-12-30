from playwright.sync_api import sync_playwright
from pathlib import Path
import os
import tempfile
import csv
path=Path(__file__).resolve().parents[1]/'dashboard'/'index.html'
output=Path(os.environ.get('AQUA_QA_OUTPUT',tempfile.mkdtemp(prefix='aqua-frontend-qa-')))
output.mkdir(parents=True,exist_ok=True)
gold=path.parents[1]/'data/gold/observations.csv'
with gold.open(encoding='utf-8-sig') as f:
 lookup={(r['reservoir'],r['date']):float(r['volume_pct']) for r in csv.DictReader(f) if r['volume_pct']}
binary=os.environ.get('CHROMIUM')
args=['--no-sandbox','--single-process','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage']
with sync_playwright() as p:
 for w,h in [(1920,1080),(768,1024),(390,844)]:
  b=p.chromium.launch(executable_path=binary,args=args,headless=True)
  page=b.new_page(viewport={'width':w,'height':h},locale='pt-BR',device_scale_factor=1,reduced_motion='reduce')
  errors=[];remote=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
  page.goto(path.as_uri(),wait_until='load',timeout=60000)
  page.wait_for_function('window.aquaNexus?.snapshot().scene')
  page.wait_for_function('window.aquaNexus?.snapshot().scene?.drawCalls>0',timeout=60000)
  width=page.evaluate('[document.documentElement.scrollWidth,window.innerWidth]')
  assert width[0]<=width[1]+1,(w,h,width)
  rect=page.locator('.webgl').bounding_box()
  snap=page.evaluate('window.aquaNexus.snapshot()')
  sc=snap['scene']; assert sc['sceneKind']=='generic-conceptual-hydraulic-facility'
  assert rect['width']>100 and rect['height']>100 and rect['x']>=-1 and rect['x']+rect['width']<=w+1,(w,rect)
  val=lookup[snap['state']['reservoir'],snap['state']['date']]
  assert abs(sc['volumePct']-val)<1e-7 and abs(sc['waterHeight']-(.35+5.15*min(100,max(0,val))/100))<1e-7,(w,sc)
  assert page.locator('#sceneName').inner_text()==snap['state']['reservoir']
  for btn in page.locator('#sceneLegend [data-lake]').all():
   r=btn.bounding_box()
   assert r and r['x']>=rect['x']-1 and r['x']+r['width']<=rect['x']+rect['width']+1,(w,r,rect)
  page.screenshot(path=str(output/f'aqua_{w}.png'),full_page=False)
  page.locator('#reservoir').focus();page.locator('#reservoir').press('Home');page.locator('#reservoir').press('ArrowDown')
  assert page.locator('#selectedReservoir').inner_text()=='Jaguari-Jacareí'
  page.locator('#mode2d').click();assert page.locator('#fallback').is_visible() and not page.locator('.webgl').is_visible()
  page.locator('#mode2d').click();assert not page.locator('#fallback').is_visible() and page.locator('.webgl').is_visible()
  page.locator('#reservoir').select_option('Sistema Cantareira')
  page.locator('[data-view=mlops]').click()
  assert 'CHECAGEM RETROSPECTIVA EXTERNA' in page.locator('#externalCheck').inner_text()
  chart=page.evaluate("document.querySelector('#forecastPlot').data.map(x=>({name:x.name,x:x.x,y:x.y}))")
  assert len(chart)==2 and chart[1]['name']=='Observação pontual externa',chart
  assert not errors and not remote,(errors,remote)
  print(w,h,'OK',width,'webgl',snap['webgl'],'chart',chart,'no errors/network',flush=True)
  page.screenshot(path=str(output/f'aqua_mlops_{w}.png'),full_page=False)
  b.close()
 # No-WebGL fallback
 b=p.chromium.launch(executable_path=binary,args=args+['--disable-webgl'],headless=True)
 page=b.new_page(viewport={'width':1280,'height':720})
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(path.as_uri(),wait_until='load')
 page.wait_for_function('window.aquaNexus?.snapshot().state.mode2d')
 assert page.locator('#fallback').is_visible() and not page.evaluate('window.aquaNexus.snapshot().webgl') and not errors
 print('No WebGL fallback OK',flush=True);b.close()
