"""Interactive DSP pipeline on the Stage 2 standardized recordings."""
import io, json, base64, subprocess, os, threading
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import signal
import matplotlib
matplotlib.use('Agg')
from matplotlib.figure import Figure
from core.digital_filtering import fir_design, nonlinear, score
from core.spectral import fft_radix2, axis_basis
from core.convolution import convolve
ROOT=Path(__file__).resolve().parent
METHODS=['Raw','Moving average','Gaussian','Savitzky-Golay','FIR low-pass','IIR causal','IIR zero-phase','Median','Hampel','IIR high-pass']
RUST_METHODS=METHODS[:5]
WINDOWS=['boxcar','hann','hamming','blackman']
PLOT_LOCK=threading.Lock()

def rust_path():
    name='enose-dsp.exe' if os.name=='nt' else 'enose-dsp'
    return ROOT/'rust'/'target'/'release'/name

def rust_call(op,*vectors):
    exe=rust_path()
    if not exe.is_file(): raise ValueError('Rust executable unavailable; build with cargo build --release.')
    data='\n'.join(' '.join(format(float(v),'.17g') for v in x) for x in vectors)+'\n'
    res=subprocess.run([str(exe),op],input=data,text=True,capture_output=True,check=True,timeout=30)
    return np.fromstring(res.stdout,sep=' ')

def segments(a,x,dataset,channel):
    valid=np.isfinite(a)&np.isfinite(x);dt=np.diff(a)
    if dataset=='calibration':
        if channel.startswith('G'): valid &= x>=-1000
        good=np.isclose(dt,1.,rtol=0,atol=1e-8)
    elif dataset=='fruit':
        positive=dt[np.isfinite(dt)&(dt>0)]; limit=3*np.median(positive) if positive.size else 0
        good=np.isfinite(dt)&(dt>0)&(dt<=limit)
    else: good=np.isfinite(dt)&(dt>0)
    out=[];start=None
    for i,ok in enumerate(valid):
        if not ok:
            if start is not None:out.append((start,i));start=None
        elif start is None:start=i
        elif not good[i-1]:out.append((start,i));start=i
    if start is not None:out.append((start,len(x)))
    return out

def parameters(method,m,fc,order,sigma):
    if method not in METHODS:raise ValueError('Unknown filter')
    if m<3 or m>501 or m%2==0:raise ValueError('Window must be odd, 3–501')
    if not 0<fc<.5 or not 1<=order<=8 or not 0<sigma<=100:raise ValueError('Invalid cutoff, order or sigma')
    h=sos=None
    if method=='Moving average':h=np.ones(m)/m
    elif method=='Gaussian':h=np.exp(-.5*((np.arange(m)-m//2)/sigma)**2);h/=h.sum()
    elif method=='Savitzky-Golay':h=signal.savgol_coeffs(m,2)
    elif method=='FIR low-pass':h=fir_design(m,fc)
    elif method.startswith('IIR'):sos=signal.butter(order,fc,fs=1.,btype='highpass' if method=='IIR high-pass' else 'lowpass',output='sos')
    return h,sos

def apply(x,a,meta,channel,method,m=21,fc=.05,order=2,sigma=3.,baseline='None',engine='Python'):
    h,sos=parameters(method,m,fc,order,sigma)
    if engine not in ('Python','Rust'):raise ValueError('Invalid engine')
    if engine=='Rust' and method not in RUST_METHODS:raise ValueError('Rust bridge supports Raw and convolution kernels only; choose Python for other filters.')
    if baseline not in ('None','Initial mean (10 samples)'):raise ValueError('Invalid baseline')
    x=np.array(x,float,copy=True);segs=segments(a,x,meta['dataset'],channel);raw=np.full_like(x,np.nan);y=np.full_like(x,np.nan)
    for s,e in segs:
        v=x[s:e].copy();n=len(v)
        if baseline!='None':v-=v[:10].mean()
        raw[s:e]=v
        if method=='Raw':y[s:e]=v
        elif h is not None and n>=m:
            f=rust_call('conv',v,h) if engine=='Rust' else convolve(v,h,'valid');y[s+m//2:e-m//2]=f
        elif sos is not None:
            if method=='IIR causal':y[s:e]=signal.sosfilt(sos,v,zi=signal.sosfilt_zi(sos)*v[0])[0]
            elif n>3*(order+1):y[s:e]=signal.sosfiltfilt(sos,v,padlen=3*(order+1))
        elif method in ('Median','Hampel') and n>=m:
            med,hamp,_=nonlinear(v,m);y[s+m//2:e-m//2]=med if method=='Median' else hamp
    return raw,y,segs,h,sos

def longest_pair(x,y,segs):
    runs=[]
    for s,e in segs:
        b=np.isfinite(x[s:e])&np.isfinite(y[s:e]);d=np.diff(np.r_[False,b,False].astype(int));runs.extend((s+i,s+j) for i,j in zip(np.where(d==1)[0],np.where(d==-1)[0]))
    return max(runs,key=lambda z:z[1]-z[0],default=(0,0))

def amplitude(x,fs,window,engine):
    n=len(x);L=1<<(n-1).bit_length();w=signal.get_window(window,n,fftbins=True);v=np.pad((x-x.mean())*w,(0,L-n))
    if engine=='Rust':mag=rust_call('fftmag',v)[:L//2+1]
    else:mag=np.abs(fft_radix2(v)[:L//2+1])
    amp=mag/w.sum();amp[1:-1]*=2
    return np.fft.rfftfreq(L,1/fs),amp

def calculate(x,a,meta,channel,method='Moving average',m=21,fc=.05,order=2,sigma=3.,baseline='None',window='hann',engine='Python'):
    if window not in WINDOWS:raise ValueError('Unknown spectral window')
    raw,y,segs,h,sos=apply(x,a,meta,channel,method,m,fc,order,sigma,baseline,engine)
    s,e=longest_pair(raw,y,segs);n,rms,rr=score(raw,y,segs,np.isfinite(raw)&np.isfinite(y));f=A=B=np.array([]);unit='cycles/sample'
    if e-s>=8:
        fs,unit=axis_basis(meta,a[s:e]);f,A=amplitude(raw[s:e],fs,window,engine);_,B=amplitude(y[s:e],fs,window,engine)
    response_f=response_db=np.array([])
    if h is not None:response_f,H=signal.freqz(h,worN=512,fs=1.)
    elif sos is not None:response_f,H=signal.sosfreqz(sos,worN=512,fs=1.);H=H**2 if method!='IIR causal' else H
    if len(response_f):response_db=20*np.log10(np.maximum(abs(H),1e-8))
    valid=y[np.isfinite(y)];stats={'valid_samples':int(n),'spectrum_samples':int(e-s) if e-s>=8 else 0,'rms_change':None if not np.isfinite(rms) else float(rms),'roughness_ratio':None if not np.isfinite(rr) else float(rr),'filtered_mean':float(valid.mean()) if len(valid) else None,'filtered_rms':float(np.sqrt(np.mean(valid**2))) if len(valid) else None,'filtered_peak_abs':float(np.max(abs(valid))) if len(valid) else None,'candidate_segments':len(segs)}
    return dict(axis=a,raw=raw,filtered=y,segments=segs,f=f,A=A,B=B,unit=unit,response_f=response_f,response_db=response_db,stats=stats,meta=meta,channel=channel,method=method,baseline=baseline,engine=engine)

def render(result):
    with PLOT_LOCK:
        fig=Figure(figsize=(9.8,6.3),dpi=120,layout='constrained');ax,b,c=fig.subplots(3,1);r=result
        for i,(s,e) in enumerate(r['segments']):
            ax.plot(r['axis'][s:e],r['raw'][s:e],color='#8796a8',lw=.85,label='Raw' if i==0 else None,marker='.' if e-s==1 else None)
            ax.plot(r['axis'][s:e],r['filtered'][s:e],color='#146ba5',lw=1.25,label=r['method'] if i==0 else None,marker='.' if e-s==1 else None)
        ax.set(xlabel={'s':'Time (s)','V':'Heater voltage (V)','sample':'Stored sample index'}.get(r['meta']['axis_unit'],r['meta']['axis_unit']),ylabel='File units',title=f"{r['channel']} | {r['method']} | {r['engine']}");
        if r['segments']:ax.legend(loc='best',fontsize=8)
        if len(r['f']):
            b.plot(r['f'],r['A'],label='Raw',color='#8796a8');b.plot(r['f'],r['B'],label='Filtered',color='#146ba5');b.legend(fontsize=8)
        else:b.text(.5,.5,'No paired segment with at least 8 samples',ha='center',va='center',transform=b.transAxes)
        b.set(xlabel='Frequency ('+r['unit']+')',ylabel='Amplitude',title='Paired spectrum | mean removed')
        if len(r['response_f']):c.plot(r['response_f'],r['response_db'],color='#146ba5');c.set_ylim(-100,5)
        else:c.text(.5,.5,'No linear transfer response for this selection',ha='center',va='center',transform=c.transAxes)
        c.set(xlabel='Normalized frequency (cycles/sample)',ylabel='Magnitude (dB)',title='Filter magnitude response')
        for aa in (ax,b,c):aa.grid(alpha=.18)
        buf=io.BytesIO();fig.savefig(buf,format='png');return buf.getvalue()

class Lab:
    def __init__(self,root):
        self.root=Path(root).resolve();self.manifest=pd.read_csv(self.root/'manifest.csv',keep_default_na=False);self.metrics=pd.read_csv(ROOT/'results/model_metrics.csv').fillna('');self.groups=list(self.manifest.dataset.unique())
    def catalog(self):
        return {k:[{'index':int(i),'name':str(r.recording_id),'samples':int(r.n_samples)} for i,r in self.manifest[self.manifest.dataset==k].iterrows()] for k in self.groups}
    def record(self,index):
        if not 0<=int(index)<len(self.manifest):raise ValueError('Unknown recording index')
        row=self.manifest.iloc[int(index)];p=(self.root/row.path).resolve()
        if not p.is_relative_to(self.root):raise ValueError('Invalid record path')
        with np.load(p,allow_pickle=False) as f:return f['x'],f['axis'],json.loads(str(f['metadata_json']))
    def info(self,index):
        x,a,m=self.record(index);return {'channels':m['channels'],'label':m['label'],'axis_unit':m['axis_unit'],'fs':m['fs'],'samples':len(a),'recording':m['recording_id'],'dataset':m['dataset']}
    def run(self,index,channel,**params):
        x,a,m=self.record(index);i=int(channel)
        if not 0<=i<x.shape[1]:raise ValueError('Invalid channel')
        r=calculate(x[:,i],a,m,m['channels'][i],**params);image=render(r);metrics=self.metrics[self.metrics.dataset.str.startswith(m['dataset'])].to_dict('records')
        return {'stats':r['stats'],'plot':'data:image/png;base64,'+base64.b64encode(image).decode(),'unit':r['unit'],'meta':self.info(index),'metrics':metrics,'engine':r['engine'],'note':'Offline descriptive processing; no imputation. Model metrics are Stage 8 archived evaluations, not live predictions. Fruit spectra use sample index; missing sampling rate is not invented.'}
