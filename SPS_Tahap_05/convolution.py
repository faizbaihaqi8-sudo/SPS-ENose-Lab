"""Stage 5: reproducible convolution and descriptive smoothing of eight data groups.
Use one preselected channel per recording; no imputation and no cross-record windows.
"""
import argparse, hashlib, json, platform
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy import signal

ORDER=['beef','pork','nh3_h2','mixed_explosives','polymer','staircase','calibration','fruit']
EXPECTED=dict(zip(ORDER,[12,420,35,420,1,99,419,276]))
CHANNEL=dict(zip(ORDER,[0,0,7,4,0,0,7,0]))
WINDOW=dict(zip(ORDER,[21,5,21,9,9,5,11,5]))
METHODS=['MA','Gaussian','SG']

def convolve(x,h,mode='full'):
    x,h=np.asarray(x,float),np.asarray(h,float)
    if x.ndim!=1 or h.ndim!=1 or not x.size or not h.size or not np.isfinite(x).all() or not np.isfinite(h).all():raise ValueError('finite nonempty vectors required')
    n,m=len(x),len(h); y=np.zeros(n+m-1)
    for k in range(m): y[k:k+n]+=h[k]*x
    if mode=='full':return y
    if mode=='same':return y[(m-1)//2:(m-1)//2+n]
    if mode=='valid':
        if n<m: raise ValueError('valid requires N >= M')
        return y[m-1:n]
    raise ValueError('unknown mode')

def fir_causal(x,h):
    # Streaming implementation, zero initial state; one new sample at a time.
    x,h=np.asarray(x,float),np.asarray(h,float)
    if x.ndim!=1 or h.ndim!=1 or not len(x) or not len(h) or not np.isfinite(x).all() or not np.isfinite(h).all():raise ValueError('finite nonempty vectors required')
    state=np.zeros(len(h));out=[]
    for v in x:
        state[1:]=state[:-1].copy();state[0]=v;out.append(np.dot(h,state))
    return np.array(out)

def kernels(m):
    if m<5 or m%2==0:raise ValueError('odd window >= 5 required')
    d=m//2;k=np.arange(-d,d+1,dtype=float);sigma=m/6
    ga=np.exp(-.5*(k/sigma)**2);ga/=ga.sum()
    A=np.vander(k,3,increasing=True);sg=np.linalg.pinv(A)[0,::-1]
    return {'MA':np.ones(m)/m,'Gaussian':ga,'SG':sg}

def segments(axis,x,k):
    a=np.asarray(axis,float);x=np.asarray(x,float);valid=np.isfinite(a)&np.isfinite(x)
    dt=np.diff(a);threshold=None
    if k=='calibration':
        valid &= x>=-1000; contiguous=np.isclose(dt,1.0,rtol=0,atol=1e-8);threshold=1.0
    elif k=='fruit':
        pos=dt[np.isfinite(dt)&(dt>0)];threshold=float(3*np.median(pos)) if pos.size else 0.
        contiguous=np.isfinite(dt)&(dt>0)&(dt<=threshold)
    else:contiguous=np.isfinite(dt)&(dt>0)
    starts=[];s=None
    for i,ok in enumerate(valid):
        if not ok:
            if s is not None:starts.append((s,i));s=None
        elif s is None:s=i
        elif not contiguous[i-1]:starts.append((s,i));s=i
    if s is not None:starts.append((s,len(x)))
    return starts,threshold

def score(raw,y,groups):
    mask=np.isfinite(y)&np.isfinite(raw);n=int(mask.sum())
    if n==0:return dict(n_valid=0,rms_change=np.nan,roughness_ratio=np.nan,status='no_valid_window')
    d0=[];d1=[]
    for s,e in groups:
        ok=mask[s:e];adj=ok[1:]&ok[:-1];d0.extend(np.diff(raw[s:e])[adj]);d1.extend(np.diff(y[s:e])[adj])
    r0=np.std(d0) if len(d0)>=2 else np.nan;r1=np.std(d1) if len(d1)>=2 else np.nan
    scale=np.max(np.abs(raw[mask])); tol=np.finfo(float).eps*max(scale,1.)*16
    ratio=float(r1/r0) if np.isfinite(r0) and r0>tol else np.nan
    return dict(n_valid=n,rms_change=float(np.sqrt(np.mean((raw[mask]-y[mask])**2))),roughness_ratio=ratio,status='ok' if np.isfinite(ratio) else 'undefined_roughness')

def apply(raw,a,k,m):
    segs,threshold=segments(a,raw,k);d=m//2;hs=kernels(m);out=np.full((len(raw),3),np.nan);max_error=0.
    for s,e in segs:
        if e-s<m:continue
        for i,h in enumerate(hs.values()):
            y=convolve(raw[s:e],h,'valid');out[s+d:e-d,i]=y
            ref=np.convolve(raw[s:e],h,'valid');np.testing.assert_allclose(y,ref,rtol=1e-12,atol=1e-8);max_error=max(max_error,float(np.max(np.abs(y-ref))))
    return out,segs,threshold,max_error

def label_axis(unit):return {'s':'Time (s)','sample':'Stored sample index','V':'Heater voltage (V)'}[unit]

def plot_example(path,a,raw,out,m,meta,channel,segs):
    fig,ax=plt.subplots(figsize=(9,4.2),layout='constrained');k=meta['dataset'];irreg=k in ('fruit','calibration')
    if irreg:
        ax.plot(a,raw,'.',ms=2,label='Raw (stored)');
        for i,method in enumerate(METHODS):ax.plot(a,out[:,i],'.',ms=3,label=method)
    else:
        ax.plot(a,raw,alpha=.55,lw=1,label='Raw');
        for i,method in enumerate(METHODS):ax.plot(a,out[:,i],lw=1,label=method)
    ax.set(xlabel=label_axis(meta['axis_unit']),ylabel=channel+' (file units)',title=f'{k} | {meta["recording_id"]} | M={m}');ax.grid(alpha=.2);ax.legend(ncol=4,fontsize=8);fig.savefig(path,dpi=155);plt.close(fig)

def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--out',type=Path,default=Path(__file__).parent/'output');args=p.parse_args();src=args.input;out=args.out;fig=out/'figures';fig.mkdir(parents=True,exist_ok=True);(out/'examples').mkdir(exist_ok=True)
    manifest=pd.read_csv(src/'manifest.csv',keep_default_na=False);assert manifest.groupby('dataset').size().to_dict()==EXPECTED
    metrics=[];reps={};trade=[];maxerr=0.;counts=0
    for r in manifest.itertuples(index=False):
        with np.load(src/r.path,allow_pickle=False) as f:x=f['x'];a=f['axis'];meta=json.loads(str(f['metadata_json']))
        k=meta['dataset'];m=WINDOW[k];d=m//2;idx=CHANNEL[k];raw=x[:,idx];ch=meta['channels'][idx];y,segs,limit,err=apply(raw,a,k,m);maxerr=max(maxerr,err)
        delay_s=d/meta['fs'] if meta['fs'] is not None else np.nan;delay_v=d*.2 if k=='staircase' else np.nan
        group='fruit_nir' if k=='fruit' and x.shape[1]>1 else 'fruit_gas' if k=='fruit' else k
        for i,method in enumerate(METHODS):
            st=score(raw,y[:,i],segs);metrics.append(dict(dataset=k,group=group,recording_id=meta['recording_id'],channel=ch,method=method,M=m,n_raw=len(raw),n_segments=len(segs),n_eligible_segments=sum(e-s>=m for s,e in segs),gap_threshold=limit,axis_unit=meta['axis_unit'],delay_samples=d,delay_s=delay_s,delay_V=delay_v,**st))
        dest=out/r.path;dest.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(dest,axis=a,raw=raw,filtered=y,methods=np.array(METHODS),segments=np.asarray(segs,dtype=int).reshape(-1,2),metadata_json=json.dumps(dict(dataset=k,recording_id=meta['recording_id'],channel=ch,M=m,axis_unit=meta['axis_unit'],fs=meta['fs'],source_record=r.path)))
        with np.load(dest,allow_pickle=False) as f:
            assert np.array_equal(f['filtered'],y,equal_nan=True) and np.array_equal(f['raw'],raw,equal_nan=True) and np.array_equal(f['axis'],a,equal_nan=True)
        counts+=1
        if np.isfinite(y).any() and (group not in reps or k=='nh3_h2' and meta['recording_id']=='75.0_75.0' or k=='beef' and meta['recording_id']=='1.Inside-Outside'):
            reps[group]=(a,raw,y,m,meta,ch,segs)
        if k in ('beef','nh3_h2'):
            for mm in [5,11,21,51,101]:
                yy=convolve(raw,np.ones(mm)/mm,'valid');dd=mm//2;full=np.full(len(raw),np.nan);full[dd:len(raw)-dd]=yy
                trade.append(dict(dataset=k,recording_id=meta['recording_id'],M=mm,delay_samples=dd,delay_min=dd if k=='beef' else np.nan,**score(raw,full,[(0,len(raw))])))
    df=pd.DataFrame(metrics);df.to_csv(out/'convolution_metrics.csv',index=False);tt=pd.DataFrame(trade);tt.to_csv(out/'ma_tradeoff.csv',index=False)
    summary=df.groupby(['group','method'],sort=False).agg(records=('n_raw','size'),processed=('n_valid',lambda v:(v>0).sum()),defined_roughness=('roughness_ratio','count'),valid_centers=('n_valid','sum'),median_roughness=('roughness_ratio','median'),median_rms_change=('rms_change','median')).reset_index();summary.to_csv(out/'summary.csv',index=False)
    for group,(a,raw,y,m,meta,ch,segs) in reps.items():
        plot_example(fig/f'convolution_{group}.png',a,raw,y,m,meta,ch,segs);pd.DataFrame(dict(axis=a,raw=raw,MA=y[:,0],Gaussian=y[:,1],SG=y[:,2])).to_csv(out/'examples'/f'{group}.csv',index=False)
    # MA sweep: match the slide support convention (different valid interior per M).
    ref=tt[((tt.dataset=='beef')&(tt.recording_id=='1.Inside-Outside'))|((tt.dataset=='nh3_h2')&(tt.recording_id=='75.0_75.0'))];ref.to_csv(out/'reference_tradeoff.csv',index=False)
    figu,axs=plt.subplots(1,2,figsize=(9,4),layout='constrained');
    for k,g in ref.groupby('dataset'):
        axs[0].plot(g.M,g.roughness_ratio,'o-',label=k);axs[1].plot(g.M,g.rms_change,'o-',label=k)
    for ax,yl in zip(axs,['Roughness ratio','RMS change (file units)']):ax.set(xlabel='M (samples)',ylabel=yl);ax.grid(alpha=.2);ax.legend()
    figu.suptitle('Moving average trade-off | selected reference records');figu.savefig(fig/'ma_tradeoff.png',dpi=155);plt.close(figu)
    # Kernel spectra for equal M, normalized frequency only.
    hs=kernels(21);figu,axs=plt.subplots(1,2,figsize=(9,4),layout='constrained')
    for name,h in hs.items():
        w,H=signal.freqz(h,worN=2048);axs[0].plot(np.arange(21)-10,h,'o-',ms=2,label=name);axs[1].plot(w/(2*np.pi),20*np.log10(np.maximum(abs(H),1e-6)),label=name)
    axs[0].set(xlabel='Centered tap index',ylabel='Coefficient');axs[1].set(xlabel='Cycles/sample',ylabel='Magnitude (dB)',ylim=(-80,6));
    for ax in axs:ax.legend();ax.grid(alpha=.2)
    figu.suptitle('Equal-length smoothing kernels | M=21');figu.savefig(fig/'kernel_response.png',dpi=155);plt.close(figu)
    # Analytic and streaming validation.
    manual=convolve([1,2,3],[1,-1,2]);assert np.array_equal(manual,[1,1,3,1,6]);assert np.allclose(fir_causal([1,2,3],[1,-1,2]),manual[:3]);
    rng=np.random.default_rng(2026);x=rng.normal(size=4096);h=kernels(21)['MA'];fft_error=float(np.max(np.abs(convolve(x,h)-signal.fftconvolve(x,h))));assert fft_error<1e-10
    info=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,matplotlib=matplotlib.__version__,manifest_sha256=hashlib.sha256((src/'manifest.csv').read_bytes()).hexdigest(),records=counts,processed_records=int((df[df.method=='MA'].n_valid>0).sum()),no_window_records=int((df[df.method=='MA'].n_valid==0).sum()),metric_rows=len(df),figures=len(list(fig.glob('*.png'))),max_numpy_error=maxerr,fft_validation_error=fft_error,manual=manual.tolist(),roundtrip='PASS')
    (out/'run_info.json').write_text(json.dumps(info,indent=2));print(summary.to_string(index=False));print('\nREFERENCE\n',ref.to_string(index=False));print(json.dumps(info,indent=2));print('PASS: all records accounted for; convolution, streaming and round-trip verified')
if __name__=='__main__':main()
