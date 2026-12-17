"""Step through UrbanShift's real experiment and encode the browser frames for PowerPoint."""
from pathlib import Path
import os,json,sys,subprocess,threading,socket,time
root=Path(__file__).resolve().parents[2]
os.chdir(root)
tmp=root/'tmp/8min'
sys.path[:0]=[str(root),str(tmp/'encoder')]
import uvicorn,imageio_ffmpeg
from playwright.sync_api import sync_playwright,expect
from backend.app import app
from PIL import Image
frames=tmp/'tour'
frames.mkdir(exist_ok=True,parents=True)
assets=root/'output/8min/assets'
assets.mkdir(exist_ok=True,parents=True)
states=[]
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0))
    port=sock.getsockname()[1]
    server=uvicorn.Server(uvicorn.Config(app,log_level='warning'))
    thread=threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True)
    thread.start()
    try:
        for i in range(100):
            if server.started:break
            time.sleep(.1)
        with sync_playwright() as pw:
            b=pw.chromium.launch(channel='chrome',headless=True)
            p=b.new_page(viewport={'width':1600,'height':950},device_scale_factor=1)
            p.on('pageerror',lambda e:print(e))
            p.goto(f'http://127.0.0.1:{port}/')
            loc=p.locator
            expect(loc('.hero-number')).to_be_visible()
            def frame(state,seconds):
                i=len(states)
                p.mouse.move(3,3)
                p.wait_for_timeout(380)
                p.screenshot(path=frames/f'{i:03d}.png', animations='disabled')
                states.append({'seconds':seconds,'state':state})
            def layer(key):
                loc(f'[data-layer="{key}"]').click()
                expect(loc(".map-switch .on")).to_have_attribute("data-layer", key)
            frame('heat',6)
            layer('scatter')
            frame('scatter',2)
            layer('pillars')
            frame('pillars',3)
            layer('clusters')
            loc('.rank-list button[data-id="0"]').click()
            expect(loc('.hot-name')).to_contain_text('#01')
            frame('Ontario St',4)
            loc('.rank-list button[data-id="2"]').click()
            expect(loc('.hot-name')).to_contain_text('#03')
            frame('Michigan Ave',4)
            loc('nav a[href="#parameters"]').click()
            expect(loc('#run-title')).to_contain_text('全年模型')
            loc('#n').fill('107967')
            frame('parameters h=500',3)
            with p.expect_response("**/api/run",timeout=60000) as run:
                loc('#bw').fill('750')
            assert run.value.status==200,run.value.text()[:300]
            res=run.value.json()
            assert res['parameters']['bandwidth']==750 and res['parameters']['n']==107967
            expect(loc('#run-title')).to_contain_text('750 m')
            frame(loc('#run-title').inner_text(),4)
            loc('nav a[href="#overview"]').click()
            expect(loc('.hero-number')).to_be_visible()
            frame('overview',8)
            b.close()
    finally:
        server.should_exit=True
        thread.join(8)
gif=assets/'系统操作_离线实录.gif'
manifest=frames/'tour.txt'
manifest.write_text(''.join(f"file '{i:03d}.png'\nduration {v['seconds']}\n" for i,v in enumerate(states)),encoding='ascii')
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-f','concat','-safe','0','-i',str(manifest),'-filter_complex','[0:v]split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle','-fps_mode','vfr','-loop','0','-final_delay','800',str(gif)],check=True)
with Image.open(gif) as im:
    assert im.n_frames==len(states)
    for i,state in enumerate(states):
        im.seek(i)
        print(i,im.info['duration'],state)
        assert im.info['duration']==state['seconds']*1000
(assets/'tour_log.json').write_text(json.dumps(dict(frames=len(states),seconds_per_loop=sum(v['seconds'] for v in states),states=states,parameters=res['parameters'],metrics=res['results'][0]['metrics']),ensure_ascii=False,indent=2),encoding='utf8')
