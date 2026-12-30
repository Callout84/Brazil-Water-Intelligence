"""Render silent GIF/MP4 from actual offline Chromium interaction frames and a cover."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageChops,ImageStat
from playwright.sync_api import sync_playwright
from qa_dashboard import ROOT,LAUNCH,setup,choose,click
import argparse, base64, bisect, hashlib, subprocess, tempfile, time, json, io, os, shutil
W,H,FPS=1280,720,12
sha=lambda b:hashlib.sha256(b).hexdigest()
def ff(args):subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*args],check=True)
def cover(source,out):
    im=Image.new('RGB',(1600,900),'#06121F'); draw=ImageDraw.Draw(im)
    fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    def font(sz,b=False):return ImageFont.truetype(bold if b else fontpath,sz)
    draw.rounded_rectangle((48,38,1552,862),radius=28,outline='#214A60',width=2)
    draw.text((82,66),'01 / FUTURE INTELLIGENCE  ·  MLOPS & DIGITAL TWIN SERIES',font=font(22,True),fill='#67E8F9')
    draw.text((80,109),'AQUA NEXUS  v1.2',font=font(67,True),fill='#EAF7FF')
    draw.text((83,196),'BRAZIL WATER INTELLIGENCE',font=font(27,True),fill='#22D3EE')
    draw.text((84,240),'Cantareira • dados ANA/SAR • MLOps local • água procedural animada',font=font(23),fill='#9AB8C8')
    scr=Image.open(source).convert('RGB'); scr=ImageOps.contain(scr,(1125,570),Image.Resampling.LANCZOS);im.paste(scr,(80,290))
    draw.rounded_rectangle((1225,290,1509,840),radius=14,fill='#123149',outline='#315F75',width=2)
    draw.text((1245,318),'DADOS REAIS',font=font(17,True),fill='#67E8F9');draw.text((1245,354),'2018–2026',font=font(28,True),fill='white')
    draw.text((1245,419),'VOLUME ÚTIL',font=font(17,True),fill='#9AB8C8');draw.text((1245,453),'60,78%',font=font(42,True),fill='#34D399');draw.text((1245,511),'30/11/2026 • SAR',font=font(16),fill='#B4CEDB')
    draw.text((1245,572),'MODELO RIDGE',font=font(17,True),fill='#A78BFA');draw.text((1245,609),'MAE 0,916 pp',font=font(26,True),fill='#EAF7FF');draw.text((1245,648),'358 origens de teste',font=font(17),fill='#B4CEDB')
    draw.text((1245,725),'HEWERSON',font=font(21,True),fill='white');draw.text((1245,754),'FRANCELINO',font=font(21,True),fill='white');draw.text((1245,796),'Portfólio educacional',font=font(16),fill='#9AB8C8');draw.text((82,873),'Maquete 3D conceitual • sem telemetria ao vivo • desenvolvimento assistido por IA',font=font(15),fill='#9AB8C8')
    im.save(out)
def main(path,out):
    out.mkdir(parents=True,exist_ok=True);h=sha(path.read_bytes()); count=0; log=[]; actual_motion=[]
    with tempfile.TemporaryDirectory(prefix='aqua-demo-') as td:
        folder=Path(td); cached={}; normalized_fullscreen=0; normalized_keys=set()
        def append(data,n=1):
            nonlocal count,normalized_fullscreen
            # Normalize only actual compositor/screenshot frames to the delivery canvas.
            k=sha(data); normal=cached.get(k)
            if normal is None:
                img=Image.open(io.BytesIO(data)).convert('RGB')
                # Headless Chromium fullscreen may paint exactly one quarter of a
                # compositor screenshot, leaving the other three quadrants black.
                # Normalize only the device-rendered rectangular panel; no fake pixels.
                w,h=img.size;gray=img.convert('L')
                quads=[gray.crop(b) for b in [(w//2,0,w,h//2),(0,h//2,w//2,h),(w//2,h//2,w,h)]]
                if all(ImageStat.Stat(q).mean[0]<.4 for q in quads) and ImageStat.Stat(gray.crop((0,0,w//2,h//2))).mean[0]>8:
                    img=img.crop((0,0,w//2,h//2));normalized_keys.add(k)
                img=ImageOps.fit(img,(W,H),Image.Resampling.LANCZOS); buf=io.BytesIO();img.save(buf,format='JPEG',quality=93);normal=buf.getvalue();cached[k]=normal
            if k in normalized_keys:normalized_fullscreen+=n
            f=folder/f'{count:05d}.jpg';f.write_bytes(normal);count+=1
            for i in range(n-1):os.link(f,folder/f'{count:05d}.jpg');count+=1
        with sync_playwright() as p:
            exe=os.environ.get('CHROMIUM');b=p.chromium.launch(executable_path=exe,args=LAUNCH+(['--single-process'] if exe else []),headless=True)
            ctx,pg,err,net,console=setup(b,path,W,H)
            pg.locator('#menu').click();pg.wait_for_timeout(220)
            snap=lambda:pg.evaluate('aquaNexus.snapshot()')
            assert snap()['webgl'] and snap()['scene']['motionEnabled']
            assert snap()['state']['date']=='2026-11-30' and not snap()['state']['playing']
            cdp=ctx.new_cdp_session(pg)
            def capture_png():
                return base64.b64decode(cdp.send('Page.captureScreenshot',{'format':'png','fromSurface':True})['data'])
            def hold(sec,label):
                info=snap();log.append({'segment':label,'frame':count,'date':info['state']['date'],'reservoir':info['state']['reservoir'],'view':info['state'].get('view'),'playing':info['state']['playing'],'motion_enabled':info['scene']['motionEnabled'] if info['scene'] else None});append(capture_png(),round(sec*FPS))
            # Real dashboard screenshot as cover, without invented 3D or simulated values.
            pg.set_viewport_size({'width':1600,'height':900});pg.wait_for_timeout(300)
            (out/'cover_source.png').write_bytes(capture_png())
            pg.set_viewport_size({'width':W,'height':H});pg.wait_for_timeout(300)
            hold(1.2,'Resumo histórico observado em 30/11/2026')
            # The fullscreen panel exposes the actual water motion controls and readout.
            click(pg,'#fullscreen');pg.wait_for_function('document.fullscreenElement!==null',timeout=15000)
            choose(pg,'#quality','medium');click(pg,'#iso')
            assert snap()['scene']['visibleCascadeCount']==8
            def motion_segment(label,sec,n):
                initial=snap();sc=initial['scene'];assert sc['motionEnabled'] and sc['visibleCascadeCount']>0 and not initial['state']['playing']
                rect=pg.locator('canvas.webgl').bounding_box()
                crop=(max(0,int(rect['x'])),max(0,int(rect['y'])),min(W,int(rect['x']+rect['width'])),min(H,int(rect['y']+rect['height'])))
                begin=time.monotonic();shots=[];states=[];elapsed=[]
                log.append({'segment':label,'frame':count,'date':initial['state']['date'],'reservoir':initial['state']['reservoir'],'view':initial['state']['view'],'playing':False,'motion_enabled':True})
                for i in range(n):
                    # Successive, authentic Chromium compositor frames, no interpolation or synthetic motion.
                    pg.wait_for_timeout(90)
                    shots.append(capture_png());states.append(snap());elapsed.append(time.monotonic()-begin)
                unique=len({sha(r) for r in shots})
                assert unique>=max(4,n//2),(label,unique,n)
                assert all(r['state']['date']==initial['state']['date'] and r['state']['reservoir']==initial['state']['reservoir'] and r['scene']['camera']==sc['camera'] and r['scene']['volumePct']==sc['volumePct'] and r['scene']['waterHeight']==sc['waterHeight'] and r['scene']['motionEnabled'] and r['scene']['visibleCascadeCount']==8 for r in states)
                assert states[-1]['scene']['animationTime']>states[0]['scene']['animationTime']
                assert states[-1]['scene']['renderedFrames']>states[0]['scene']['renderedFrames']
                dif=ImageChops.difference(Image.open(io.BytesIO(shots[0])).convert('RGB').crop(crop),Image.open(io.BytesIO(shots[-1])).convert('RGB').crop(crop)).convert('L')
                pixels=dif.width*dif.height; changed=sum(dif.histogram()[3:]);assert changed>pixels*.003,(label,changed,pixels)
                # Map sequential captures to a fixed delivery timeline at 12fps, retaining every source frame.
                samples=round(sec*FPS);assert samples>=n
                for i in range(samples):append(shots[min(n-1,int(i*n/samples))])
                actual_motion.append({'segment':label,'method':'real successive Chromium compositor screenshots, retimed, no interpolation','captured_frames':n,'unique_frames':unique,'date':initial['state']['date'],'reservoir':initial['state']['reservoir'],'camera':sc['camera'],'observed_volume_pct':sc['volumePct'],'fixed_water_height':sc['waterHeight'],'visible_cascades':8,'visual_seconds_from':states[0]['scene']['animationTime'],'visual_seconds_to':states[-1]['scene']['animationTime'],'rendered_frames_from':states[0]['scene']['renderedFrames'],'rendered_frames_to':states[-1]['scene']['renderedFrames'],'changed_canvas_pixels':changed,'canvas_pixels':pixels,'changed_canvas_ratio':changed/pixels,'elapsed_capture_seconds':elapsed[-1],'source_frame_sha256':[sha(r) for r in shots],'capture_elapsed_seconds':elapsed})
                print('MOTION',label,n,unique,'changed',changed,'elapsed',elapsed[-1],flush=True)
            motion_segment('Água em movimento, câmera isométrica e data fixa',4.0,16)
            click(pg,'#waterMotionToggle');pg.wait_for_timeout(200)
            paused1=snap();a=capture_png();pg.wait_for_timeout(900);b2=capture_png();paused2=snap()
            assert not paused2['scene']['motionEnabled'] and paused1['scene']['animationTime']==paused2['scene']['animationTime'] and paused1['scene']['cascadeTime']==paused2['scene']['cascadeTime']
            rect=pg.locator('canvas.webgl').bounding_box();crop=(max(0,int(rect['x'])),max(0,int(rect['y'])),min(W,int(rect['x']+rect['width'])),min(H,int(rect['y']+rect['height'])))
            d=ImageChops.difference(Image.open(io.BytesIO(a)).convert('RGB').crop(crop),Image.open(io.BytesIO(b2)).convert('RGB').crop(crop))
            assert d.getbbox() is None,'Canvas did not freeze'
            actual_motion.append({'segment':'Pausa da água, data fixa','method':'two actual Chromium compositor screenshots 900ms apart','captured_frames':2,'unique_frames':len({sha(a),sha(b2)}),'date':paused2['state']['date'],'visual_seconds_before':paused1['scene']['animationTime'],'visual_seconds_after':paused2['scene']['animationTime'],'canvas_pixels_identical':True,'source_frame_sha256':[sha(a),sha(b2)]})
            hold(1.8,'Água pausada; data e volume histórico inalterados')
            click(pg,'#focus');click(pg,'#waterMotionToggle')
            motion_segment('Água retomada, detalhe do vertedouro e data fixa',4.0,16)
            click(pg,'#waterMotionToggle');click(pg,'#aerial');hold(1.2,'Vista aérea da maquete conceitual')
            click(pg,'#fullscreen');pg.wait_for_function('document.fullscreenElement===null',timeout=15000)
            click(pg,'#nav [data-view="mlops"]',450);hold(1.5,'MLOps executado localmente — métricas e versão')
            click(pg,'#nav [data-view="executive"]',350);click(pg,'#iso')
            pg.evaluate('window.scrollTo(0,0)');hold(1.0,'Retorno ao resumo histórico do dashboard')
            assert not err and not net and not console,(err,net,console)
            b.close()
        mp4=out/'AQUA_NEXUS_Demo.mp4';gif=out/'AQUA_NEXUS_Demo.gif'
        ff(['-framerate',str(FPS),'-i',str(folder/'%05d.jpg'),'-vf','scale=1280:720:flags=lanczos','-c:v','libx264','-pix_fmt','yuv420p','-preset','fast','-crf','20','-movflags','+faststart',str(mp4)])
        ff(['-i',str(mp4),'-filter_complex','[0:v]fps=12,scale=960:540:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff:max_colors=192[p];[b][p]paletteuse=dither=bayer:bayer_scale=3','-loop','0',str(gif)])
    cover(out/'cover_source.png',out/'AQUA_NEXUS_Capa.png')
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(mp4)]));v=probe['streams'][0];assert int(v['nb_frames'])==count and 10<=float(probe['format']['duration'])<=18 and len(probe['streams'])==1 and v['codec_type']=='video'
    ff(['-i',str(mp4),'-f','null','-'])
    with Image.open(gif) as im:frames=im.n_frames;size=im.size;dur=0
    with Image.open(gif) as im:
        for k in range(im.n_frames):im.seek(k);im.load();dur+=im.info.get('duration',0)
    sample_indices=[round(i*(count-1)/7) for i in range(8)]
    selected='+'.join(f'eq(n\\,{i})' for i in sample_indices)
    ff(['-i',str(mp4),'-vf',f'select={selected},scale=426:240,tile=4x2','-frames:v','1',str(out/'video_contact.png')])
    proof={'html_sha256':h,'frames':count,'fps':FPS,'silent_video':True,'mp4':{'bytes':mp4.stat().st_size,'width':v['width'],'height':v['height'],'duration_s':float(probe['format']['duration']),'sha256':sha(mp4.read_bytes()),'decode_all_frames_exit_code':0},'gif':{'frames':frames,'width':size[0],'height':size[1],'duration_ms':dur,'bytes':gif.stat().st_size,'sha256':sha(gif.read_bytes())},'actual_interactions':log,'compositor_capture':actual_motion,'cover':{'source':'assets/cover_source.png','source_sha256':sha((out/'cover_source.png').read_bytes()),'width':1600,'height':900,'sha256':sha((out/'AQUA_NEXUS_Capa.png').read_bytes())},'capture_note':'Real consecutive browser screenshots, retimed at 12 fps for presentation; no temporal interpolation or fabricated frames. Historical data remains fixed during moving-water segments. Padded fullscreen screenshots are cropped to the actual rendered panel and spatially upscaled.','fullscreen_padded_frames_normalized':normalized_fullscreen,'no_remote_requests':True,'no_js_errors':True}
    (ROOT/'docs/qa_media.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n');print(json.dumps(proof,ensure_ascii=False,indent=2));assert h==sha(path.read_bytes())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--html',type=Path,default=ROOT/'dashboard/index.html');p.add_argument('--output',type=Path,default=ROOT/'assets');a=p.parse_args();main(a.html.resolve(),a.output.resolve())
