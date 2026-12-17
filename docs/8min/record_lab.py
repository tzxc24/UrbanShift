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
frames=tmp/'lab'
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
            p=b.new_page(viewport={'width':1376,'height':810},device_scale_factor=1)
            p.goto(f'http://127.0.0.1:{port}/#lab')
            expect(p.locator('#steps-info')).to_contain_text('待启动',timeout=30000)
            for i in range(60):
                info=p.locator('#steps-info').inner_text()
                states.append(info)
                p.screenshot(path=frames/f'{i:03d}.png',animations='disabled')
                if '已收敛' in info:break
                p.locator('#step').click()
            print('states',len(states),states[0],states[-1])
            assert '已收敛' in states[-1] and '293' in states[0]
            b.close()
    finally:
        server.should_exit=True
        thread.join(8)
gif=assets/'迭代实验室_真实轨迹.gif'
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-framerate','3','-i',str(frames/'%03d.png'),'-filter_complex','[0:v]split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle','-loop','0','-final_delay','195',str(gif)],check=True)
with Image.open(gif) as im:
    n=im.n_frames
    assert len(states)==n
    length=0
    for i in range(n):
        im.seek(i);length+=im.info.get('duration',0)
result={'frames':len(states),'seconds_per_loop':length/1000,'source':'UrbanShift #lab, real, seed 1, h=500 m, one frame per evaluation','states':states}
(assets/'lab_log.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
print(gif.stat().st_size,length)
