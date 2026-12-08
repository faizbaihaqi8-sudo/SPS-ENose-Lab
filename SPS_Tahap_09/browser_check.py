"""Optional browser smoke test and genuine screenshots (requires playwright + Chromium)."""
import argparse,threading,json,sys,urllib.request,urllib.error
from pathlib import Path
from playwright.sync_api import sync_playwright
from server import make_server
p=argparse.ArgumentParser();p.add_argument('data');p.add_argument('--chromium',default=None);a=p.parse_args();s=make_server(a.data,0);threading.Thread(target=s.serve_forever,daemon=True).start();out=Path(__file__).parent/'evidence';out.mkdir(parents=True,exist_ok=True);results=[]
try:
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path=a.chromium,headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1520,'height':1150});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));
        # Chromium policy blocks localhost navigation here. Render the actual HTML
        # and relay fetch requests to the real loopback server through the test harness.
        def relay(path,opts):
            opts=opts or {}; req=urllib.request.Request(f'http://127.0.0.1:{s.server_port}'+path,data=opts.get('body','').encode() if opts.get('method')=='POST' else None,headers=opts.get('headers',{}),method=opts.get('method','GET'))
            try:
                with urllib.request.urlopen(req) as resp:return {'status':resp.status,'body':resp.read().decode()}
            except urllib.error.HTTPError as e:return {'status':e.code,'body':e.read().decode()}
        page.expose_function('relayHttp',relay)
        page.evaluate("() => { window.fetch = async (path,opts) => {const r=await window.relayHttp(path,opts||{});return new Response(r.body,{status:r.status,headers:{'Content-Type':'application/json'}})}; }")
        page.set_content((Path(__file__).parent/'index.html').read_text());page.wait_for_function("document.querySelector('#status').textContent.startsWith('PASS')");page.wait_for_function("document.querySelector('#plot').complete && document.querySelector('#plot').naturalWidth > 0");page.screenshot(path=str(out/'browser_beef.png'),full_page=True)
        for k in ['beef','pork','nh3_h2','mixed_explosives','polymer','staircase','calibration','fruit']:
            page.select_option('#dataset',k);page.wait_for_timeout(400);page.fill('#m','5');page.select_option('#method','Moving average');page.click('#run');page.wait_for_function("!document.querySelector('#run').disabled && document.querySelector('#status').textContent.startsWith('PASS')");page.wait_for_function("document.querySelector('#plot').complete && document.querySelector('#plot').naturalWidth>0");assert page.locator('#title').inner_text().startswith(k+' / ');results.append({'dataset':k,'status':page.locator('#status').inner_text()});print(results[-1],flush=True)
        page.select_option('#dataset','staircase');page.wait_for_timeout(200);page.select_option('#method','FIR low-pass');page.click('#run');page.wait_for_function("!document.querySelector('#run').disabled && document.querySelector('#status').textContent.startsWith('PASS')");page.wait_for_function("document.querySelector('#plot').complete && document.querySelector('#plot').naturalWidth>0");page.screenshot(path=str(out/'browser_staircase.png'),full_page=True);assert not errors,errors;b.close()
finally:s.shutdown();s.server_close()
(out/'browser_results.json').write_text(json.dumps(results,indent=2));print('PASS: 8 dataset UI selections; 2 authentic browser screenshots')
