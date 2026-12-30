from playwright.sync_api import sync_playwright
from pathlib import Path
import argparse,base64,io,json,hashlib,os
from PIL import Image
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
BASE_ARGS=['--no-sandbox','--disable-dev-shm-usage']
SOFTWARE_ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']
def chromium_args(executable=None,hardware=False):
    return BASE_ARGS+([] if hardware else SOFTWARE_ARGS)+(['--single-process'] if executable else [])
checks=[]
def ck(name,val,detail=None):
    checks.append({'name':name,'pass':bool(val),'detail':detail})
    print('PASS' if val else 'FAIL',name,str(detail or '')[:350],flush=True)
def snap(pg):return pg.evaluate('()=>aquaNexus.snapshot()')
def scene(pg):return pg.evaluate('()=>aquaNexus.snapshot().scene')
def image(pg):
    b=pg.locator('canvas.webgl').evaluate("c=>c.toDataURL('image/png').split(',')[1]")
    return Image.open(io.BytesIO(base64.b64decode(b))).convert('RGB')
def box(im,area):
    return im.crop(tuple(int(a*n) for a,n in zip(area,[im.width,im.height,im.width,im.height])))
UP=(.52,.18,.70,.36)
CASCADE=(.39,.49,.54,.64)
DOWN=(.39,.75,.50,.89)
def diff(a,b,area):
    x=np.array(box(a,area)).astype('int16');y=np.array(box(b,area)).astype('int16')
    d=np.abs(x-y)
    return {'pixels':int(x.shape[0]*x.shape[1]),'changed_ge3_fraction':float((d.max(axis=2)>=3).mean()),'mae':float(d.mean()),'std_luminance_a':float(x.mean(axis=2).std()),'std_luminance_b':float(y.mean(axis=2).std()),'bright_a':float((x.min(axis=2)>165).mean()),'bright_b':float((y.min(axis=2)>165).mean())}
def context(b,path,res=(1280,720),reduced=False,mobile=False):
    c=b.new_context(viewport={'width':res[0],'height':res[1]},device_scale_factor=1,has_touch=mobile,is_mobile=mobile,reduced_motion='reduce' if reduced else 'no-preference')
    p=c.new_page()
    errors=[];remote=[];console=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('request',lambda r:remote.append(r.url) if r.url.startswith(('https:','http:')) else None)
    p.on('console',lambda m:console.append(m.text) if m.type=='error' else None)
    p.goto(path.as_uri(),wait_until='load',timeout=120000)
    p.wait_for_function('window.aquaNexus?.snapshot().scene?.drawCalls>0',timeout=120000)
    return c,p,errors,remote,console
def stable_capture(pg,secs=.75):
    a=scene(pg);im=image(pg)
    pg.wait_for_timeout(int(secs*1000))
    if a['motionEnabled']:
        # Slow software renderers must produce another actual frame, not simply a timer tick.
        pg.wait_for_function("(a)=>aquaNexus.snapshot().scene.animationTime>a.animationTime && aquaNexus.snapshot().scene.renderedFrames>a.renderedFrames",arg=a,timeout=60000)
    b=scene(pg);im2=image(pg)
    return a,im,b,im2
def click(pg,id):pg.locator('#'+id).click(timeout=30000)
def wait_new_frame(pg,old):
    pg.wait_for_function('(n)=>aquaNexus.snapshot().scene.renderedFrames>n',arg=old,timeout=60000)
def set_quality(pg,q):
    old=scene(pg)['renderedFrames'];pg.locator('#quality').select_option(q);wait_new_frame(pg,old)
def click_and_render(pg,id):
    old=scene(pg)['renderedFrames'];click(pg,id);wait_new_frame(pg,old)
def wait_motion(pg,t):
    pg.wait_for_function('(t)=>aquaNexus.snapshot().scene.motionEnabled && aquaNexus.snapshot().scene.animationTime>t',arg=t,timeout=60000)
def main(output,executable=None,hardware=False):
    global OUT
    OUT=Path(output);OUT.mkdir(parents=True,exist_ok=True)
    launch_args=chromium_args(executable,hardware)
    checks.clear()
    path=ROOT/'index.html'
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=executable,args=launch_args,headless=True)
        version=browser.version
        c,pg,err,net,con=context(browser,path)
        ck('root file WebGL',snap(pg)['webgl'] and 'v1.2' in pg.title(),pg.title())
        ck('default water moving, historical replay off',scene(pg)['motionEnabled'] and not snap(pg)['state']['playing'])
        pg.screenshot(path=str(OUT/'desktop-default.png'))
        click_and_render(pg,'spillwayToggle');ck('cascade disabled',scene(pg)['visibleCascadeCount']==0 and not scene(pg)['flowIllustrative'])
        for q in ['low','medium','high']:
            set_quality(pg,q)
            a,im,b,im2=stable_capture(pg,1.4)
            im.save(OUT/f'{q}-water-A.png');im2.save(OUT/f'{q}-water-B.png')
            d=diff(im,im2,UP)
            ck(f'{q}: actual reservoir reflection/wave pixels move independently of spillway',d['changed_ge3_fraction']>.01 and d['mae']>.2 and b['animationTime']>a['animationTime'] and b['visibleCascadeCount']==0,d)
            ck(f'{q}: actual data/level and camera stay fixed',a['volumePct']==b['volumePct'] and a['waterHeight']==b['waterHeight'] and a['camera']==b['camera'],{'volume':a['volumePct'],'target':a['waterHeight'],'frames':b['renderedFrames']-a['renderedFrames'],'seconds':b['animationTime']-a['animationTime'],'drawCalls':b['drawCalls'],'triangles':b['triangles']})
        set_quality(pg,'low')
        # actual cascade and downstream foam movement and enabled/disabled pixel contrast
        click_and_render(pg,'spillwayToggle');ck('cascade restores 8 meshes',scene(pg)['visibleCascadeCount']==8 and scene(pg)['flowIllustrative'])
        a,im,b,im2=stable_capture(pg,1.6)
        im.save(OUT/'cascade-on-A.png');im2.save(OUT/'cascade-on-B.png')
        dc=diff(im,im2,CASCADE);dd=diff(im,im2,DOWN)
        ck('cascade animation actual pixels',dc['changed_ge3_fraction']>.01 and b['cascadeTime']>a['cascadeTime'],dc)
        ck('downstream actual foam/reflection pixels move',dd['changed_ge3_fraction']>.01,dd)
        # Freeze the exact water frame (screenshot not static fallback) before toggling flow.
        click_and_render(pg,'waterMotionToggle')
        pg.wait_for_timeout(200)
        a,im,b,im2=stable_capture(pg,1)
        im.save(OUT/'freeze-A.png');im2.save(OUT/'freeze-B.png')
        d=diff(im,im2,UP)
        ck('manual freeze holds animation and exact visual pixels',not b['motionEnabled'] and a['animationTime']==b['animationTime'] and a['cascadeTime']==b['cascadeTime'] and d['changed_ge3_fraction']<.001,d)
        ck('button semantics',pg.locator('#waterMotionToggle').get_attribute('aria-pressed')=='false' and 'Animar' in pg.locator('#waterMotionToggle').inner_text())
        click_and_render(pg,'spillwayToggle')
        off=image(pg);off.save(OUT/'frozen-cascade-off.png')
        ck('flow toggle visual cascade change despite frozen time',diff(im2,off,CASCADE)['changed_ge3_fraction']>.01 and scene(pg)['visibleCascadeCount']==0 and scene(pg)['animationTime']==b['animationTime'],diff(im2,off,CASCADE))
        ck('flow toggle does not alter upstream frozen reflection',diff(im2,off,UP)['changed_ge3_fraction']<.001,diff(im2,off,UP))
        # Play historical timeline with water frozen; dates change independently.
        click(pg,'restart');start=snap(pg)['state']['date'];t=scene(pg)['animationTime']
        click(pg,'play');pg.wait_for_function('(d)=>aquaNexus.snapshot().state.date!==d',arg=start,timeout=60000);click(pg,'play')
        after=snap(pg)
        ck('historical play/pause independent from frozen water time',after['state']['date']!=start and not after['state']['playing'] and after['scene']['animationTime']==t,{'start':start,'date':after['state']['date'],'time':t})
        click(pg,'waterMotionToggle')
        wait_motion(pg,t);t2=scene(pg)['animationTime']
        ck('manual resume with historical date stationary',t2>t and not snap(pg)['state']['playing'] and snap(pg)['state']['date']==after['state']['date'],{'t0':t,'t1':t2})
        click(pg,'mode2d');pg.wait_for_timeout(300);s0=scene(pg);pg.wait_for_timeout(700);s1=scene(pg)
        ck('2D fallback suspends WebGL time and disables controls',pg.locator('#fallback').is_visible() and pg.locator('#waterMotionToggle').is_disabled() and s0['animationTime']==s1['animationTime'])
        click(pg,'mode2d');wait_motion(pg,s1['animationTime'])
        ck('return 3D resumes independent visual time',not pg.locator('#fallback').is_visible() and not pg.locator('#waterMotionToggle').is_disabled() and scene(pg)['animationTime']>s1['animationTime'])
        ck('root layout no horizontal overflow',pg.evaluate('document.documentElement.scrollWidth<=innerWidth+1'))
        ck('root errors/network absent',not err and not net and not con,{'errors':err,'net':net,'console':con})
        browser.close()
        # Test dashboard file independently, reduced motion/mobile.
        b=p.chromium.launch(executable_path=executable,args=launch_args,headless=True)
        c,pg,err,net,con=context(b,ROOT/'dashboard/index.html',(390,844),True,True)
        a,im,b0,im2=stable_capture(pg,1)
        ck('dashboard mobile reduced-motion default freezes actual water pixels',not a['motionEnabled'] and a['animationTime']==b0['animationTime'] and diff(im,im2,UP)['changed_ge3_fraction']<.001,diff(im,im2,UP))
        ck('dashboard mobile no horizontal overflow',pg.evaluate('document.documentElement.scrollWidth<=innerWidth+1'))
        pg.locator('#waterMotionToggle').tap(timeout=30000);wait_motion(pg,a['animationTime'])
        ck('mobile touch opt-in re-enables water motion',scene(pg)['motionEnabled'] and scene(pg)['animationTime']>a['animationTime'])
        pg.locator('#waterMotionToggle').tap(timeout=30000)
        ck('mobile touch pause works',not scene(pg)['motionEnabled'])
        pg.screenshot(path=str(OUT/'dashboard-mobile.png'))
        ck('dashboard mobile errors/network absent',not err and not net and not con,{'errors':err,'net':net,'console':con});b.close()
    report={'sha_root':hashlib.sha256(path.read_bytes()).hexdigest(),'sha_dashboard':hashlib.sha256((ROOT/'dashboard/index.html').read_bytes()).hexdigest(),'browser':version,'total':len(checks),'passed':sum(x['pass'] for x in checks),'checks':checks,'roi':{'upstream':UP,'cascade':CASCADE,'downstream':DOWN},'note':'Visual-only shader pixel statistics of actual WebGL canvas, not physical hydraulic measurements. '+('Hardware/default renderer requested.' if hardware else 'Software rasterization requested.')}
    (OUT/'qa.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print('TOTAL',report['passed'],report['total'],flush=True)
    assert all(x['pass'] for x in checks), 'Water motion QA failed; see qa.json'

if __name__=='__main__':
    ap=argparse.ArgumentParser(description='Actual Chromium Living Water acceptance tests')
    ap.add_argument('--output',type=Path,default=Path(os.environ.get('AQUA_QA_OUTPUT', str(ROOT/'assets'/'qa_water_motion'))))
    ap.add_argument('--chromium',default=os.environ.get('CHROMIUM'),help='Optional compatible Chromium path; otherwise use Playwright-installed Chromium.')
    ap.add_argument('--hardware',action='store_true',help='Use default graphics backend instead of explicitly requesting software SwiftShader.')
    opt=ap.parse_args()
    main(opt.output.resolve(),opt.chromium,opt.hardware)
