"""Render silent GIF/MP4 from actual offline Chromium interaction frames and a cover."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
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
    draw.text((80,109),'AQUA NEXUS  v1.1',font=font(67,True),fill='#EAF7FF')
    draw.text((83,196),'BRAZIL WATER INTELLIGENCE',font=font(27,True),fill='#22D3EE')
    draw.text((84,240),'Cantareira • dados ANA/SAR • MLOps local • nova maquete 3D',font=font(23),fill='#9AB8C8')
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
        folder=Path(td); cached={}
        def append(data,n=1):
            nonlocal count
            # Normalize only actual compositor/screenshot frames to the delivery canvas.
            k=sha(data); normal=cached.get(k)
            if normal is None:
                img=Image.open(io.BytesIO(data)).convert('RGB'); img=ImageOps.fit(img,(W,H),Image.Resampling.LANCZOS); buf=io.BytesIO();img.save(buf,format='JPEG',quality=93);normal=buf.getvalue();cached[k]=normal
            f=folder/f'{count:05d}.jpg';f.write_bytes(normal);count+=1
            for i in range(n-1):os.link(f,folder/f'{count:05d}.jpg');count+=1
        with sync_playwright() as p:
            exe=os.environ.get('CHROMIUM');b=p.chromium.launch(executable_path=exe,args=LAUNCH+(['--single-process'] if exe else []),headless=True)
            ctx,pg,err,net,console=setup(b,path,W,H)
            pg.locator('#menu').click();pg.wait_for_timeout(220)
            # Default reference observed at end of data, actual dashboard pixels.
            pg.screenshot(path=str(out/'cover_source.png'))
            def hold(sec,label):
                info=pg.evaluate('aquaNexus.snapshot()');log.append({'segment':label,'frame':count,'date':info['state']['date'],'reservoir':info['state']['reservoir'],'view':info['state'].get('view'),'playing':info['state']['playing']});append(pg.screenshot(type='jpeg',quality=94),round(sec*FPS))
            def move_date(d):choose(pg,'#date',d)
            hold(1.4,'Resumo oficial histórico 30/11')
            move_date('2026-01-13');hold(1.4,'Comparação período de menor volume')
            choose(pg,'#reservoir','Atibainha');click(pg,'#focus');hold(1.2,'Atibainha selecionada + câmera detalhada')
            click(pg,'#spillwayToggle');hold(.6,'Fluxo ilustrativo desligado');click(pg,'#spillwayToggle');hold(.6,'Fluxo ilustrativo ligado');click(pg,'#aerial');hold(.9,'Vista aérea');click(pg,'#iso');choose(pg,'#reservoir','Sistema Cantareira')
            choose(pg,'#start','2026-11-01');choose(pg,'#end','2026-11-30');click(pg,'#restart');choose(pg,'#speed','5')
            # Capture actual compositor pixels at successive moments. On software
            # WebGL, direct screenshots are more reliable than CDP screencast.
            capture=[];observed_dates=[]
            log.append({'segment':'Reprodução histórica em velocidade 1x','frame':count,'date':pg.locator('#date').input_value()})
            choose(pg,'#quality','low');choose(pg,'#speed','1')
            click(pg,'#play',0);begin=time.monotonic()
            for _ in range(9):
                pg.wait_for_timeout(220)
                capture.append((time.monotonic()-begin,pg.screenshot(type='jpeg',quality=94,timeout=90000)))
                observed_dates.append(pg.locator('#date').input_value())
            after=pg.locator('#date').input_value()
            if pg.evaluate('aquaNexus.snapshot().state.playing'):click(pg,'#play')
            unique=len({sha(r[1]) for r in capture});assert unique>=4
            assert len(set(observed_dates))>=2
            samples=round(3.8*FPS)
            for i in range(samples):
                # Preserve actual sequence, retimed to fit the short GIF.
                ind=min(len(capture)-1,int(i*len(capture)/samples));append(capture[ind][1])
            actual_motion.append({'method':'real sequential Chromium compositor screenshots; retimed for GIF','captured_frames':len(capture),'unique_frames':unique,'end_date':after,'observed_dates':observed_dates,'elapsed_capture_seconds':capture[-1][0]})
            choose(pg,'#quality','medium')
            hold(.7,'Pausa e data histórica atualizada');click(pg,'#mode2d');hold(.9,'Alternativa 2D');click(pg,'#mode2d');
            # Collapsed navigation is still present; show MLOps and static analytics.
            click(pg,'#nav [data-view="mlops"]',450);hold(2,'MLOps executado localmente — métricas e versão')
            click(pg,'#nav [data-view="executive"]',350);hold(1.2,'Dashboard e exportação CSV')
            assert not err and not net and not console,(err,net,console)
            b.close()
        mp4=out/'AQUA_NEXUS_Demo.mp4';gif=out/'AQUA_NEXUS_Demo.gif'
        ff(['-framerate',str(FPS),'-i',str(folder/'%05d.jpg'),'-vf','scale=1280:720:flags=lanczos','-c:v','libx264','-pix_fmt','yuv420p','-preset','fast','-crf','20','-movflags','+faststart',str(mp4)])
        ff(['-i',str(mp4),'-filter_complex','[0:v]fps=12,scale=960:540:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff:max_colors=192[p];[b][p]paletteuse=dither=bayer:bayer_scale=3','-loop','0',str(gif)])
    cover(out/'cover_source.png',out/'AQUA_NEXUS_Capa.png')
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(mp4)]));v=probe['streams'][0];assert int(v['nb_frames'])==count and float(probe['format']['duration'])>=10
    with Image.open(gif) as im:frames=im.n_frames;size=im.size;dur=0
    with Image.open(gif) as im:
        for k in range(im.n_frames):im.seek(k);im.load();dur+=im.info.get('duration',0)
    ff(['-i',str(mp4),'-vf','fps=1/2,scale=426:240,tile=4x2','-frames:v','1',str(out/'video_contact.png')])
    proof={'html_sha256':h,'frames':count,'fps':FPS,'silent_video':True,'mp4':{'bytes':mp4.stat().st_size,'width':v['width'],'height':v['height'],'duration_s':float(probe['format']['duration']),'sha256':sha(mp4.read_bytes())},'gif':{'frames':frames,'width':size[0],'height':size[1],'duration_ms':dur,'bytes':gif.stat().st_size,'sha256':sha(gif.read_bytes())},'actual_interactions':log,'compositor_capture':actual_motion,'no_remote_requests':True,'no_js_errors':True}
    (ROOT/'docs/qa_media.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n');print(json.dumps(proof,ensure_ascii=False,indent=2));assert h==sha(path.read_bytes())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--html',type=Path,default=ROOT/'dashboard/index.html');p.add_argument('--output',type=Path,default=ROOT/'assets');a=p.parse_args();main(a.html.resolve(),a.output.resolve())
