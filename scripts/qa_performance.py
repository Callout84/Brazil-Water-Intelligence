"""Indicative local software-WebGL benchmark; not a performance guarantee."""
import json,os,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
from qa_dashboard import ROOT,LAUNCH,setup,choose
HTML=ROOT/'index.html'
def main():
    report={'html_sha256':hashlib.sha256(HTML.read_bytes()).hexdigest(),'viewport':[1280,720],'environment':'Chromium SwiftShader software, local; no dedicated GPU','measurements':[]}
    with sync_playwright() as p:
        exe=os.environ.get('CHROMIUM')
        b=p.chromium.launch(executable_path=exe,args=LAUNCH+(['--single-process'] if exe else []),headless=True)
        ctx,pg,errors,remote,con=setup(b,HTML,1280,720)
        for quality in ['low','medium','high']:
            choose(pg,'#quality',quality)
            pg.wait_for_timeout(350)
            sample=pg.evaluate("""async()=>{const begin=aquaNexus.snapshot().scene, t=performance.now(), times=[]; for(let i=0;i<10;i++) await new Promise(r=>requestAnimationFrame(x=>{times.push(x);r()})); const end=aquaNexus.snapshot().scene; return {quality:end.quality,elapsed_ms:performance.now()-t,mean_raf_ms:(times.at(-1)-times[0])/(times.length-1),rendered_scene_frames:end.renderedFrames-begin.renderedFrames,draw_calls:end.drawCalls,triangles:end.triangles,shadow:end.shadowEnabled,js_heap_bytes:performance.memory?.usedJSHeapSize??null};}""")
            report['measurements'].append(sample)
            print(sample,flush=True)
            assert sample['quality']==quality and sample['draw_calls']>0 and sample['mean_raf_ms']>0
        report['errors']=errors;report['remote_requests']=remote;report['console_errors']=con
        assert not errors and not remote and not con
        b.close()
    (ROOT/'docs/qa_performance_v11.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
