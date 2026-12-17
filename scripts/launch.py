"""Classroom launcher. Loopback only; optional --check stops after a real HTTP smoke test."""
import argparse, os, sys, time, json, socket, threading, webbrowser
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.chdir(ROOT)
import uvicorn

def launch():
    ap=argparse.ArgumentParser()
    ap.add_argument('--check',action='store_true')
    ap.add_argument('--no-browser',action='store_true')
    ap.add_argument('--port',type=int,default=8632)
    args=ap.parse_args()
    with socket.socket() as sock:
        for port in range(args.port,args.port+20):
            try:
                sock.bind(('127.0.0.1',port))
                break
            except OSError: continue
        else: raise RuntimeError('No free loopback port')
        sock.listen(128)
        sock.setblocking(False)
        server=uvicorn.Server(uvicorn.Config('backend.app:app',host='127.0.0.1',port=port))
        url=f'http://127.0.0.1:{port}/'
        print(f'UrbanShift    {url}     Press Ctrl+C to stop.',flush=True)
        ok=threading.Event()
        def wait_for_app():
            for _ in range(300):
                if server.should_exit: return
                if server.started:
                    try:
                        with urlopen(url+'api/health',timeout=8) as r: health=json.load(r)
                        if not health['ready']: raise RuntimeError('Missing data or saved results. Run run_experiments.bat.')
                        with urlopen(url,timeout=8) as r: assert 'urbanshift' in r.read().decode('utf8').lower()
                        print('HTTP ready',health,flush=True)
                        ok.set()
                        if not args.check and not args.no_browser: webbrowser.open(url)
                        if args.check: server.should_exit=True
                        return
                    except Exception as e: print(e,flush=True)
                time.sleep(0.25)
            if args.check: server.should_exit=True
        threading.Thread(target=wait_for_app,daemon=True).start()
        server.run(sockets=[sock])
        if not ok.is_set(): raise SystemExit(1)
if __name__=='__main__': launch()

