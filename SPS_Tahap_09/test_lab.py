import os, threading, json, urllib.request
from pathlib import Path
import numpy as np
import pytest
from scipy import signal
from lab import Lab,calculate,apply,amplitude,segments,rust_path,rust_call,METHODS
from server import make_server
DATA=Path(os.environ.get('ENOSE_DATA','../SPS_Tahap_02/output'))
@pytest.fixture(scope='module')
def lab(): return Lab(DATA)
META={'dataset':'beef','axis_unit':'s','fs':1.,'recording_id':'synthetic'}
def test_catalog(lab): assert len(lab.groups)==8 and sum(map(len,lab.catalog().values()))==1682
@pytest.mark.parametrize('dataset',['beef','pork','nh3_h2','mixed_explosives','polymer','staircase','calibration','fruit'])
def test_dataset(lab,dataset):
    index=lab.catalog()[dataset][0]['index'];x,a,m=lab.record(index);r=calculate(x[:,0],a,m,m['channels'][0],m=5)
    assert len(r['filtered'])==len(a) and r['stats']['valid_samples']>=0
    assert r['stats']['valid_samples']<=len(a)
    if dataset in ('pork','nh3_h2','fruit'):assert r['unit']=='cycles/sample'
@pytest.mark.parametrize('method',METHODS)
def test_filter(method):
    a=np.arange(128.);x=np.ones(128)*5;r=calculate(x,a,META,'test',method=method,m=9)
    y=r['filtered'];assert np.isfinite(y).any();assert np.allclose(y[np.isfinite(y)],0 if method=='IIR high-pass' else 5,atol=1e-9)
def test_spectrum():
    x=2*np.cos(2*np.pi*np.arange(64)*5/64);f,A=amplitude(x,64,'boxcar','Python');assert f[np.argmax(A)]==5 and np.isclose(max(A),2)
def test_gap():
    x=np.array([1,1,1,-5000,1,1,1.]);a=np.arange(7.);m={'dataset':'calibration'};raw,y,s,_,_=apply(x,a,m,'G01','Moving average',m=3);assert s==[(0,3),(4,7)] and np.isnan(y[3]) and np.isfinite(y).sum()==2
def test_short():
    r=calculate(np.ones(3),np.arange(3),META,'test',m=21);assert r['stats']['valid_samples']==0 and len(r['f'])==0
def test_validation():
    with pytest.raises(ValueError):calculate(np.ones(20),np.arange(20),META,'test',m=4)
def test_http(lab):
    s=make_server(DATA,0);threading.Thread(target=s.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{s.server_port}'
    try:
        assert 'E-Nose Signal Processing Lab' in urllib.request.urlopen(url).read().decode()
        cat=json.load(urllib.request.urlopen(url+'/api/catalog'));assert len(cat['catalog'])==8
        p=json.dumps({'index':0,'channel':0,'m':21}).encode();req=urllib.request.Request(url+'/api/run',data=p,headers={'Content-Type':'application/json'});r=json.load(urllib.request.urlopen(req));assert r['plot'].startswith('data:image/png;base64,') and r['stats']['valid_samples']==2200 and r['metrics']
    finally:s.shutdown();s.server_close()
@pytest.mark.skipif(not rust_path().exists(),reason='Rust executable not built')
def test_rust_bridge():
    x=np.arange(16.);h=np.array([1.,2.,3.]);assert np.allclose(rust_call('conv',x,h),np.convolve(x,h,'valid'));assert np.allclose(rust_call('fftmag',x),abs(np.fft.fft(x)),atol=1e-10)
