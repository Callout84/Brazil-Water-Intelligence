"""Record v1.4 actual Chromium screenshots (silent, retimed, no invented frames)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageChops, ImageStat
from playwright.sync_api import sync_playwright
from qa_dashboard import ROOT, LAUNCH, setup, choose, click
import argparse, base64, hashlib, io, json, os, subprocess, tempfile, time
W,H,FPS=1280,720,12
sha=lambda b:hashlib.sha256(b).hexdigest()
def ff(args): subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*args],check=True)
def cover(source,out):
    im=Image.new('RGB',(1600,900),'#06121F'); draw=ImageDraw.Draw(im)
    fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    def font(sz,b=False):return ImageFont.truetype(bold if b else fontpath,sz)
    draw.rounded_rectangle((48,38,1552,862),radius=28,outline='#214A60',width=2)
    draw.text((82,66),'01 / FUTURE INTELLIGENCE  ·  MLOPS & DIGITAL TWIN SERIES',font=font(22,True),fill='#67E8F9')
    draw.text((80,109),'AQUA NEXUS  v1.4',font=font(67,True),fill='#EAF7FF')
    draw.text((83,196),'BRAZIL WATER INTELLIGENCE',font=font(27,True),fill='#22D3EE')
    draw.text((84,240),'Cantareira • dados ANA/SAR • Predictive Intelligence • MLOps',font=font(23),fill='#9AB8C8')
    scr=Image.open(source).convert('RGB'); scr=ImageOps.contain(scr,(1125,570),Image.Resampling.LANCZOS);im.paste(scr,(80,290))
    draw.rounded_rectangle((1225,290,1509,840),radius=14,fill='#123149',outline='#315F75',width=2)
    draw.text((1245,318),'DADOS REAIS',font=font(17,True),fill='#67E8F9');draw.text((1245,354),'2018–2026',font=font(28,True),fill='white')
    draw.text((1245,419),'VOLUME ÚTIL',font=font(17,True),fill='#9AB8C8');draw.text((1245,453),'60,78%',font=font(42,True),fill='#34D399');draw.text((1245,511),'30/11/2026 • SAR',font=font(16),fill='#B4CEDB')
    draw.text((1245,572),'CHAMPION RIDGE v2',font=font(17,True),fill='#A78BFA');draw.text((1245,609),'MAE 0,916 pp',font=font(26,True),fill='#EAF7FF');draw.text((1245,648),'5 séries candidatas D+7',font=font(17),fill='#B4CEDB')
    draw.text((1245,725),'HEWERSON',font=font(21,True),fill='white');draw.text((1245,754),'FRANCELINO',font=font(21,True),fill='white');draw.text((1245,796),'Portfólio educacional',font=font(16),fill='#9AB8C8');draw.text((82,873),'Maquete 3D conceitual • sem telemetria ao vivo • desenvolvimento assistido por IA',font=font(15),fill='#9AB8C8')
    im.save(out)
def main(path,out):
    out.mkdir(parents=True,exist_ok=True)
    html_hash=sha(path.read_bytes());log=[];frames=[];motion=[]
    def add(raw,sec):
        im=Image.open(io.BytesIO(raw)).convert('RGB')
        assert im.size==(W,H),im.size
        # Reject accidental headless compositor padding rather than delivering black bars.
        gray=im.convert('L');w,h=gray.size
        assert all(ImageStat.Stat(gray.crop(box)).mean[0]>2 for box in [(w//2,0,w,h//2),(0,h//2,w//2,h),(w//2,h//2,w,h)]), 'black quadrant in capture'
        frames.extend([raw]*max(1,round(sec*FPS)))
    with sync_playwright() as p:
        exe=os.environ.get('CHROMIUM') or None
        b=p.chromium.launch(executable_path=exe,args=LAUNCH+(['--single-process'] if exe else []),headless=True)
        ctx,pg,errors,net,console=setup(b,path,W,H,reduced=True)
        snap=lambda:pg.evaluate('aquaNexus.snapshot()')
        assert snap()['webgl']
        cdp=ctx.new_cdp_session(pg)
        capture=lambda:base64.b64decode(cdp.send('Page.captureScreenshot',{'format':'png','fromSurface':True})['data'])
        def wait_render():
            pg.wait_for_timeout(350)
            pg.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        def top():
            pg.evaluate('window.scrollTo(0,0)');wait_render()
        def show(sel):
            pg.locator(sel).evaluate("(e)=>{e.scrollIntoView({block:'start',behavior:'instant'})}");wait_render()
        def hold(label,sec):
            st=snap();raw=capture()
            log.append({'segment':label,'frame':len(frames),'date':st['state']['date'],'reservoir':st['state']['reservoir'],'view':st['state']['view'],'sha256':sha(raw)})
            add(raw,sec);print('CAPTURE',label,'frame',len(frames),flush=True)
        # Capture the complete executive screen in the authored visual identity.
        click(pg,'#menu');choose(pg,'#quality','low')
        pg.set_viewport_size({'width':1600,'height':900});top()
        (out/'cover_source.png').write_bytes(capture());cover(out/'cover_source.png',out/'AQUA_NEXUS_Capa.png')
        pg.set_viewport_size({'width':W,'height':H});top()
        hold('Visão executiva: série histórica e indicadores de evolução',1.2)
        # The water demonstration uses rendered compositor frames at fixed history date.
        show('#sceneContainer');click(pg,'#waterMotionToggle')
        pg.wait_for_function('aquaNexus.snapshot().scene.animationTime>0',timeout=60000)
        r=pg.locator('canvas.webgl').bounding_box()
        crop=(max(0,int(r['x'])),max(0,int(r['y'])),min(W,int(r['x']+r['width'])),min(H,int(r['y']+r['height'])))
        shots=[];states=[];begin=time.monotonic()
        for i in range(5):
            pg.wait_for_timeout(140)
            shots.append(capture());states.append(snap());print('WATER',i+1,'/5',flush=True)
        assert len({sha(o) for o in shots})>=4
        assert all(s['state']['date']==states[0]['state']['date'] and s['scene']['volumePct']==states[0]['scene']['volumePct'] and s['scene']['camera']==states[0]['scene']['camera'] for s in states)
        diff=ImageChops.difference(Image.open(io.BytesIO(shots[0])).convert('RGB').crop(crop),Image.open(io.BytesIO(shots[-1])).convert('RGB').crop(crop)).convert('L')
        changed=sum(diff.histogram()[3:]);assert changed>1000,changed
        log.append({'segment':'Living Water: movimento independente da data histórica','frame':len(frames),'date':states[0]['state']['date'],'reservoir':states[0]['state']['reservoir'],'view':'executive'})
        for raw in shots:add(raw,0.45)
        click(pg,'#waterMotionToggle')
        t=snap()['scene']['animationTime'];pg.wait_for_timeout(500);assert snap()['scene']['animationTime']==t
        motion.append({'source_frames':len(shots),'unique_source_frames':len({sha(o) for o in shots}),'changed_canvas_pixels':changed,'observed_date':states[0]['state']['date'],'volume_pct':states[0]['scene']['volumePct'],'pause_clock_frozen':True,'elapsed_capture_seconds':time.monotonic()-begin,'source_frame_sha256':[sha(o) for o in shots]})
        hold('Animação pausada',0.8)
        # Real historical playback, separate from decorative water animation.
        choose(pg,'#start','2026-11-01');choose(pg,'#end','2026-11-30');click(pg,'#restart');choose(pg,'#speed','2')
        show('#sceneContainer');click(pg,'#play',0);history_frames=[];history_dates=[]
        for i in range(3):
            pg.wait_for_timeout(250);history_frames.append(capture());history_dates.append(snap()['state']['date'])
        if snap()['state']['playing']:click(pg,'#play')
        assert len(set(history_dates))>=2,history_dates
        log.append({'segment':'Reprodução histórica real independente da animação','frame':len(frames),'dates':history_dates,'source_frame_sha256':[sha(o) for o in history_frames]})
        for raw in history_frames:add(raw,.4)
        click(pg,'#reset')
        choose(pg,'#reservoir','Atibainha');choose(pg,'#date','2026-10-12');top()
        hold('Indicadores reagem ao reservatório e à data',1.2)
        click(pg,'#nav [data-view="reservoirs"]');top()
        hold('Análise individual observada, volumes e sazonalidade',1.8)
        show('#candidateMetrics');hold('Três modelos comparados temporalmente; candidatos experimentais',1.8)
        show('#candidateIntervals');hold('Cobertura e largura históricas; bandas para previsões futuras bloqueadas',1.3)
        click(pg,'#nav [data-view="meteorology"]');top()
        hold('Inteligência meteorológica: integração bloqueada, evidências e fontes',1.7)
        choose(pg,'#reservoir','Sistema Cantareira');click(pg,'#nav [data-view="mlops"]');top()
        hold('MLOps: champion original, promoção bloqueada',1.25)
        assert not errors and not net and not console,(errors,net,console)
        b.close()
    with tempfile.TemporaryDirectory(prefix='aqua14-demo-') as td:
        folder=Path(td)
        cache={}
        for i,raw in enumerate(frames):
            key=sha(raw);dest=folder/f'{i:05d}.jpg'
            if key in cache:os.link(cache[key],dest)
            else:Image.open(io.BytesIO(raw)).convert('RGB').save(dest,quality=94);cache[key]=dest
        mp4=out/'AQUA_NEXUS_Demo.mp4';gif=out/'AQUA_NEXUS_Demo.gif'
        ff(['-framerate',str(FPS),'-i',str(folder/'%05d.jpg'),'-c:v','libx264','-pix_fmt','yuv420p','-preset','fast','-crf','20','-movflags','+faststart',str(mp4)])
        ff(['-i',str(mp4),'-filter_complex','[0:v]fps=12,scale=960:540:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff:max_colors=192[p];[b][p]paletteuse=dither=bayer:bayer_scale=3','-loop','0',str(gif)])
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(mp4)]));v=info['streams'][0]
    assert len(info['streams'])==1 and v['codec_type']=='video' and int(v['nb_frames'])==len(frames) and 10<=float(info['format']['duration'])<=15
    ff(['-i',str(mp4),'-f','null','-'])
    with Image.open(gif) as im:
        n=im.n_frames;sz=im.size;duration=0
        for i in range(n):
            im.seek(i);im.load();duration+=im.info.get('duration',0)
            g=im.convert('L');w,h=g.size
            assert all(ImageStat.Stat(g.crop(box)).mean[0]>2 for box in [(w//2,0,w,h//2),(0,h//2,w//2,h),(w//2,h//2,w,h)]),i
    samples=[round(i*(len(frames)-1)/7) for i in range(8)]
    selected='+'.join(f'eq(n\\,{i})' for i in samples)
    ff(['-i',str(mp4),'-vf',f'select={selected},scale=426:240,tile=4x2','-frames:v','1',str(out/'video_contact.png')])
    result={'html_sha256':html_hash,'frames':len(frames),'fps':FPS,'silent_video':True,'water_motion':motion,'interactions':log,'mp4':{'sha256':sha(mp4.read_bytes()),'width':v['width'],'height':v['height'],'duration_s':float(info['format']['duration']),'bytes':mp4.stat().st_size},'gif':{'sha256':sha(gif.read_bytes()),'width':sz[0],'height':sz[1],'duration_ms':duration,'frames':n,'bytes':gif.stat().st_size},'cover':{'source_sha256':sha((out/'cover_source.png').read_bytes()),'sha256':sha((out/'AQUA_NEXUS_Capa.png').read_bytes()),'width':1600,'height':900},'contact_sheet':{'sha256':sha((out/'video_contact.png').read_bytes()),'sampled_frames':samples},'decode_all_mp4_frames_exit_code':0,'gif_decoded_all_frames_no_black_quadrant':True,'no_js_errors':True,'no_remote_requests':True,'note':'Capturas reais de Chromium, retimadas a 12 fps; não representam FPS, nem dados artificiais.'}
    (ROOT/'docs/qa_media_v14.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    assert sha(path.read_bytes())==html_hash
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--html',type=Path,default=ROOT/'index.html');p.add_argument('--output',type=Path,default=ROOT/'assets');a=p.parse_args();main(a.html.resolve(),a.output.resolve())
