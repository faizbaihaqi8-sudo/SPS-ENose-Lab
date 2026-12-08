"""Stage 7: digital filtering on stage 2 NPZ records. Cutoffs in cycles/sample.
No resampling, no crossing gaps, no sentinel replacement. Offline comparison.
"""
import argparse,json,platform,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import scipy
from scipy import signal
from numpy.lib.stride_tricks import sliding_window_view
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ORDER=['beef','pork','nh3_h2','mixed_explosives','polymer','staircase','calibration','fruit']
EXPECTED=dict(zip(ORDER,[12,420,35,420,1,99,419,276]))
CHANNEL=dict(zip(ORDER,[0,0,7,4,0,0,7,0]))
# taps, normalized cutoff cycles/sample, Butterworth order, nonlinear window
PARAM=dict(zip(ORDER,[(21,.05,2,7),(9,.15,2,5),(21,.05,2,7),(21,.03,4,7),(21,.05,2,7),(5,.20,2,5),(11,.05,2,7),(5,.15,2,5)]))
METHODS=['FIR','IIR_causal','IIR_zero_phase','Median','Hampel']

def fir_design(m,fc,kind='lowpass'):
    if m<3 or m%2!=1:raise ValueError('odd tap count >=3 required')
    q=np.arange(m)-m//2;w=np.hamming(m)
    def ideal(c):
        if not 0<c<.5:raise ValueError('cutoff must be in (0,0.5)')
        return 2*c*np.sinc(2*c*q)
    if kind=='lowpass':h=ideal(fc);ref=0.
    elif kind=='highpass':h=-ideal(fc);h[m//2]+=1;ref=.5
    elif kind in ('bandpass','bandstop'):
        a,b=fc
        if a>=b:raise ValueError('unordered edges')
        h=ideal(b)-ideal(a);ref=(a+b)/2
        if kind=='bandstop':h=-h;h[m//2]+=1;ref=0.
    else:raise ValueError('unknown kind')
    h*=w;gain=np.sum(h*np.cos(2*np.pi*ref*q))
    return h/gain

def butter_first(fc,kind='lowpass'):
    if not 0<fc<.5:raise ValueError('invalid cutoff')
    c=np.tan(np.pi*fc);a=np.array([1.,(c-1)/(c+1)])
    if kind=='lowpass':b=np.array([c,c])/(1+c)
    elif kind=='highpass':b=np.array([1.,-1.])/(1+c)
    else:raise ValueError('unsupported kind')
    return b,a

def df2t(b,a,x,zi=None):
    b,a,x=map(lambda v:np.asarray(v,float),(b,a,x));n=max(len(a),len(b))-1
    if not len(a) or not len(b) or a[0]==0:raise ValueError('bad coefficients')
    b=np.pad(b/a[0],(0,n+1-len(b)));a=np.pad(a/a[0],(0,n+1-len(a)))
    z=np.zeros(n) if zi is None else np.array(zi,float,copy=True);y=np.empty_like(x)
    if z.shape!=(n,):raise ValueError('bad state')
    for i,v in enumerate(x):
        y[i]=b[0]*v+(z[0] if n else 0)
        if n:z=np.r_[z[1:],0.]+b[1:]*v-a[1:]*y[i]
    return y,z

def nonlinear(x,m,nsigma=3.):
    x=np.asarray(x,float)
    if m<3 or m%2!=1 or len(x)<m or not np.isfinite(x).all():raise ValueError('invalid window')
    a=sliding_window_view(x,m);med=np.median(a,axis=1);mad=np.median(np.abs(a-med[:,None]),axis=1);center=x[m//2:len(x)-m//2];mask=np.abs(center-med)>nsigma*1.4826*mad
    return med,np.where(mask,med,center),mask

def segments(axis,x,k):
    a=np.asarray(axis,float);x=np.asarray(x,float);valid=np.isfinite(a)&np.isfinite(x);dt=np.diff(a)
    if k=='calibration':valid &= x>=-1000;contiguous=np.isclose(dt,1.,rtol=0,atol=1e-8)
    elif k=='fruit':
        pos=dt[np.isfinite(dt)&(dt>0)];limit=3*np.median(pos) if pos.size else 0.;contiguous=np.isfinite(dt)&(dt>0)&(dt<=limit)
    else:contiguous=np.isfinite(dt)&(dt>0)
    res=[];s=None
    for i,ok in enumerate(valid):
        if not ok:
            if s is not None:res.append((s,i));s=None
        elif s is None:s=i
        elif not contiguous[i-1]:res.append((s,i));s=i
    if s is not None:res.append((s,len(x)))
    return res

def apply(x,a,k):
    m,fc,order,nw=PARAM[k];h=fir_design(m,fc);sos=signal.butter(order,fc,fs=1.,output='sos');pad=3*(order+1)
    out=np.full((len(x),5),np.nan);flags=np.zeros(len(x),bool);segs=segments(a,x,k)
    for s,e in segs:
        v=x[s:e];n=len(v)
        if n>=m:out[s+m//2:e-m//2,0]=np.convolve(v,h,'valid')
        # causal output is defined even at first sample; initialization assumes constant prior input
        out[s:e,1]=signal.sosfilt(sos,v,zi=signal.sosfilt_zi(sos)*v[0])[0]
        if n>pad:out[s:e,2]=signal.sosfiltfilt(sos,v,padtype='odd',padlen=pad)
        if n>=nw:
            med,hp,flag=nonlinear(v,nw);q=nw//2;out[s+q:e-q,3]=med;out[s+q:e-q,4]=hp;flags[s+q:e-q]=flag
    return out,flags,segs

def score(x,y,segs,mask):
    mask=mask&np.isfinite(x)&np.isfinite(y);n=int(mask.sum())
    if not n:return n,np.nan,np.nan
    d0=[];d1=[]
    for s,e in segs:
        b=mask[s:e];adj=b[1:]&b[:-1];d0.extend(np.diff(x[s:e])[adj]);d1.extend(np.diff(y[s:e])[adj])
    tol=np.finfo(float).eps*max(1,np.max(np.abs(x[mask])))*16
    rr=np.std(d1)/np.std(d0) if len(d0)>=2 and np.std(d0)>tol else np.nan
    return n,float(np.sqrt(np.mean((x[mask]-y[mask])**2))),float(rr)

def load(src,r):
    with np.load(src/r.path,allow_pickle=False) as f:return f['x'],f['axis'],json.loads(str(f['metadata_json']))

def plot_record(path,a,x,y,k,meta,ch):
    fig,axs=plt.subplots(2,1,figsize=(9,5.3),sharex=True,layout='constrained');axis='Stored sample index' if meta['axis_unit']=='sample' else 'Heater voltage (V)' if meta['axis_unit']=='V' else 'Time (s)'
    marker='.' if k in ('fruit','calibration') else None;ls='None' if marker else '-'
    for ax,ids in zip(axs,[(0,1,2),(3,4)]):
        ax.plot(a,x,alpha=.48,lw=.9,marker=marker,ls=ls,ms=2,label='Raw');
        for i in ids:ax.plot(a,y[:,i],lw=1,marker=marker,ls=ls,ms=2,label=METHODS[i])
        ax.set_ylabel(ch+' (file units)');ax.legend(fontsize=8,ncol=4);ax.grid(alpha=.2)
    axs[-1].set_xlabel(axis);fig.suptitle(f'{k} | {meta["recording_id"]}');fig.savefig(path,dpi=145);plt.close(fig)

def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--out',type=Path,default=Path(__file__).parent/'output');args=p.parse_args();src=args.input;out=args.out;fig=out/'figures';fig.mkdir(parents=True,exist_ok=True);(out/'examples').mkdir(exist_ok=True)
    manifest=pd.read_csv(src/'manifest.csv',keep_default_na=False);assert manifest.groupby('dataset').size().to_dict()==EXPECTED
    metrics=[];reps={};info_records=[]
    for r in manifest.itertuples(index=False):
        v,a,meta=load(src,r);k=meta['dataset'];idx=CHANNEL[k];x=v[:,idx];ch=meta['channels'][idx];m,fc,order,nw=PARAM[k];y,flags,segs=apply(x,a,k);common=np.isfinite(y).all(axis=1)
        group='fruit_nir' if k=='fruit' and v.shape[1]>1 else 'fruit_gas' if k=='fruit' else k
        rate=meta['fs'];axis_frequency='cycles/sample';fc_physical=np.nan
        if k=='calibration':rate=1.
        if rate is not None:axis_frequency='Hz';fc_physical=fc*rate
        if k=='staircase':axis_frequency='cycles/V';fc_physical=fc/.2
        for j,method in enumerate(METHODS):
            n,rms,rr=score(x,y[:,j],segs,common);metrics.append(dict(dataset=k,group=group,recording_id=meta['recording_id'],channel=ch,method=method,n_raw=len(x),n_output=int(np.isfinite(y[:,j]).sum()),n_common=n,rms_change_common=rms,roughness_common=rr,fc_cycles_per_sample=fc,fc_physical=fc_physical,frequency_unit=axis_frequency,fir_taps=m,iir_order=order,nonlinear_window=nw,hampel_replacements=int(flags.sum()) if j==4 else 0))
        dest=out/r.path;dest.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(dest,axis=a,raw=x,filtered=y,common_mask=common,hampel_flags=flags,segments=np.asarray(segs,int).reshape(-1,2),methods=np.array(METHODS),metadata_json=json.dumps(dict(dataset=k,recording_id=meta['recording_id'],channel=ch,axis_unit=meta['axis_unit'],fs=meta['fs'],fc_cycles_per_sample=fc,source_record=r.path)))
        with np.load(dest,allow_pickle=False) as z:assert np.array_equal(z['filtered'],y,equal_nan=True) and np.array_equal(z['raw'],x,equal_nan=True) and np.array_equal(z['axis'],a,equal_nan=True)
        info_records.append((group,bool(common.any())))
        if common.any() and group not in reps:reps[group]=(a,x,y,k,meta,ch)
    df=pd.DataFrame(metrics);df.to_csv(out/'filter_metrics.csv',index=False)
    summary=df.groupby(['group','method'],sort=False).agg(records=('n_raw','size'),processed=('n_output',lambda v:(v>0).sum()),common_records=('n_common',lambda v:(v>0).sum()),common_samples=('n_common','sum'),median_rms=('rms_change_common','median'),median_roughness=('roughness_common','median'),hampel_replacements=('hampel_replacements','sum')).reset_index();summary.to_csv(out/'summary.csv',index=False)
    for g,(a,x,y,k,meta,ch) in reps.items():
        plot_record(fig/f'filter_{g}.png',a,x,y,k,meta,ch);pd.DataFrame(dict(axis=a,raw=x,**{n:y[:,j] for j,n in enumerate(METHODS)})).to_csv(out/'examples'/f'{g}.csv',index=False)
    # Filter responses matching module example: fs=1 Hz, fc=.05 Hz.
    f=np.linspace(0,.5,2049);w=2*np.pi*f;figu,axs=plt.subplots(3,1,figsize=(9,7.2),sharex=True,layout='constrained')
    coeff=[('MA 21',np.ones(21)/21,[1]),('FIR Hamming 41',fir_design(41,.05),[1])]
    for n in (2,6):b,a=signal.butter(n,.05,fs=1);coeff.append((f'Butterworth {n}',b,a))
    for name,b,a in coeff:
        _,H=signal.freqz(b,a,worN=w);ph=np.unwrap(np.angle(H));ok=np.abs(H)>1e-3;gd=np.full_like(w,np.nan);gd[ok]=signal.group_delay((b,a),w=w[ok])[1]
        axs[0].plot(f,20*np.log10(np.maximum(np.abs(H),1e-8)),label=name);axs[1].plot(f,np.where(ok,ph,np.nan),label=name);axs[2].plot(f,np.where(ok,gd,np.nan),label=name)
    for ax,ylabel in zip(axs,['Magnitude (dB)','Phase (rad)','Group delay (samples)']):ax.set_ylabel(ylabel);ax.grid(alpha=.2);ax.legend(fontsize=8)
    axs[0].set_ylim(-100,5);axs[2].set_ylim(-1,30);axs[-1].set_xlabel('Frequency (Hz) | fs=1 Hz');figu.savefig(fig/'frequency_response.png',dpi=145);plt.close(figu)
    # Module examples: actual selected record and explicit reference parameters.
    r=manifest[manifest.dataset=='mixed_explosives'].iloc[0];v,a,meta=load(src,r);x=v[:,4];sos=signal.butter(4,.03,fs=1,output='sos');yc=signal.sosfilt(sos,x,zi=signal.sosfilt_zi(sos)*x[0])[0];yz=signal.sosfiltfilt(sos,x);peak=[float(a[np.argmax(q)]) for q in [x,yc,yz]]
    figu,ax=plt.subplots(figsize=(8,3.5),layout='constrained');
    for q,n in zip([x,yc,yz],['Raw','Causal','Zero phase']):ax.plot(a,q,label=n)
    ax.set(xlabel='Time (s)',ylabel='MOX4 (file units)',title=f'Butterworth order 4, fc=0.03 Hz | record {meta["recording_id"]}');ax.legend();ax.grid(alpha=.2);figu.savefig(fig/'causal_vs_zero.png',dpi=145);plt.close(figu)
    r=manifest[(manifest.dataset=='beef')&manifest.recording_id.str.contains('Tenderloin')].iloc[0];v,a,meta=load(src,r);x=v[:,meta['channels'].index('MQ3')];hp=signal.sosfiltfilt(signal.butter(2,1/(6*3600),fs=1/60,btype='highpass',output='sos'),x);trend=x-hp
    figu,axs=plt.subplots(2,1,figsize=(8,4.7),sharex=True,layout='constrained');axs[0].plot(a/60,x,label='Raw MQ3');axs[0].plot(a/60,trend,label='Raw − high-pass');axs[1].plot(a/60,hp,label='High-pass residual');
    for ax in axs:ax.legend();ax.grid(alpha=.2);ax.set_ylabel('File units')
    axs[1].set_xlabel('Time (min)');figu.suptitle('Tenderloin: slow component includes chemistry, not only drift');figu.savefig(fig/'drift_beef.png',dpi=145);plt.close(figu)
    # Polymer bandpass demonstration and stopband point sweep, not an optimized filter.
    edge=(1/120,2/120);target=.5/120;stop=[]
    for m in range(5,1202,2):
        h=fir_design(m,edge,'bandpass');resp=abs(np.sum(h*np.exp(-2j*np.pi*target*np.arange(m))));db=20*np.log10(max(resp,1e-15));stop.append((m,db))
        if db<=-40:break
    pd.DataFrame(stop,columns=['taps','response_db_at_0_5_cycles_per_hour']).to_csv(out/'polymer_tap_sweep.csv',index=False)
    r=manifest[manifest.dataset=='polymer'].iloc[0];v,a,meta=load(src,r);x=v[:,0];bp=np.convolve(x,h,'valid');d=m//2;f,H=signal.freqz(h,worN=16384,fs=120)
    figu,axs=plt.subplots(2,1,figsize=(8,5),layout='constrained');axs[0].plot(f,20*np.log10(np.maximum(abs(H),1e-8)));axs[0].axvspan(1,2,alpha=.15);axs[0].axvline(.5,ls='--',color='gray');axs[0].set(xlim=(0,5),ylim=(-90,5),xlabel='Cycles/hour',ylabel='Magnitude (dB)',title=f'Hamming band-pass | {m} taps');axs[1].plot(a[d:len(a)-d]/3600,bp);axs[1].set(xlabel='Time (h)',ylabel='Filtered (file units)');
    for ax in axs:ax.grid(alpha=.2)
    figu.savefig(fig/'polymer_bandpass.png',dpi=145);plt.close(figu)
    # Impulsive disturbance reference: preserve invalid sentinels and segment boundaries.
    r=manifest[(manifest.dataset=='calibration')&(manifest.recording_id=='20220419-siqingfunan-100ppm-1')].iloc[0];v,a,meta=load(src,r);x=v[:,meta['channels'].index('G31')];segs=segments(a,x,'calibration');yy=np.full((len(x),3),np.nan)
    for s,e in segs:
        if e-s>=9:
            yy[s+4:e-4,0]=np.convolve(x[s:e],np.ones(9)/9,'valid');med,ham,_=nonlinear(x[s:e],9);yy[s+4:e-4,1]=med;yy[s+4:e-4,2]=ham
    figu,axs=plt.subplots(1,3,figsize=(10,3.6),sharey=True,layout='constrained');mask=(a>=35)&(a<=275)
    for j,ax in enumerate(axs):ax.plot(a[mask],x[mask],'.',ms=2,alpha=.5,label='Raw');ax.plot(a[mask],yy[mask,j],'.',ms=2,label=['MA 9','Median 9','Hampel 9'][j]);ax.set_xlabel('Time (s)');ax.legend(fontsize=8);ax.grid(alpha=.2)
    axs[0].set_ylabel('G31 (file units)');figu.suptitle('Calibration reference recording | local impulse handling');figu.savefig(fig/'calibration_spikes.png',dpi=145);plt.close(figu)
    # First order analytic coefficient and DF-II-T check.
    b,a=butter_first(.05);br,ar=signal.butter(1,.05,fs=1);assert np.allclose(b,br) and np.allclose(a,ar)
    xx=np.random.default_rng(2026).normal(size=1000);y,_=df2t(b,a,xx);err=float(np.max(np.abs(y-signal.lfilter(b,a,xx))));assert err<1e-12
    info=dict(records=len(info_records),common_records=sum(ok for _,ok in info_records),metric_rows=len(df),figures=len(list(fig.glob('*.png'))),python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,manifest_sha256=hashlib.sha256((src/'manifest.csv').read_bytes()).hexdigest(),roundtrip='PASS',df2t_max_abs_error=err,first_order_b=b.tolist(),first_order_a=a.tolist(),explosive_peak_times_s=peak,polymer_taps=m,polymer_stop_db=db,polymer_target_met=bool(db<=-40),hampel_replacements=int(df.hampel_replacements.sum()))
    (out/'run_info.json').write_text(json.dumps(info,indent=2));print(summary.to_string(index=False));print(json.dumps(info,indent=2));print('PASS: all recordings accounted for; NPZ round-trip verified')
if __name__=='__main__':main()
