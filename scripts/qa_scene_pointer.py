"""Direct pointer picking on the actual rendered water surface, and visual QA snapshots."""
from pathlib import Path
import hashlib, json, os
from playwright.sync_api import sync_playwright
from qa_dashboard import setup, LAUNCH, check, checks
ROOT=Path(__file__).resolve().parents[1]
path=ROOT/'dashboard/index.html'
with sync_playwright() as p:
    bin=os.environ.get('CHROMIUM') or None
    browser=p.chromium.launch(executable_path=bin,args=LAUNCH+(['--single-process'] if bin else []),headless=True)
    ctx, page,err,net,con=setup(browser,path,1920,1080,False,True)
    try:
        rect=page.locator('canvas.webgl').bounding_box()
        before=page.evaluate('aquaNexus.snapshot().scene')
        # Coordinates verified against the real compositor capture at the default
        # isometric camera: central upstream water, not over HTML overlays.
        x,y=rect['x']+rect['width']*.60,rect['y']+rect['height']*.29
        check('Ponto de clique sobre o canvas WebGL',page.evaluate('([x,y])=>document.elementFromPoint(x,y).classList.contains("webgl")',[x,y]),{'x':x,'y':y})
        page.mouse.click(x,y)
        page.wait_for_timeout(400)
        after=page.evaluate('aquaNexus.snapshot().scene')
        desc=page.locator('#sceneDescription').inner_text()
        check('Raycasting real seleciona superfície do reservatório',desc.startswith('Reservatório •') and before['camera']!=after['camera'],{'description':desc,'camera_before':before['camera'],'camera_after':after['camera']})
        check('Clique na superfície não altera volume/tempo da observação',before['volumePct']==after['volumePct'] and before['waterHeight']==after['waterHeight'])
        page.screenshot(path=str(ROOT/'assets/qa_pointer_select.png'))
        check('Raycasting não gerou exceções/requisições externas',not err and not net and not con,{'errors':err,'network':net,'console':con})
    finally:
        browser.close()
result={'html_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'total':len(checks),'passed':sum(x['pass'] for x in checks),'checks':checks}
(ROOT/'docs/qa_scene_pointer.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
assert all(x['pass'] for x in checks)
