"""Stage 4: descriptive pointwise DSP, no fitting for prediction.
python signal_combination.py PATH_TO_STAGE2_OUTPUT [--out output]
"""
import argparse, json, platform, hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ORDER=['beef','pork','nh3_h2','mixed_explosives','polymer','staircase','calibration','fruit']
EXPECTED=dict(zip(ORDER,[12,420,35,420,1,99,419,276]))
PAIRS={'beef':(0,1),'pork':(0,1),'nh3_h2':(7,8),'mixed_explosives':(1,2),'polymer':(0,1),'staircase':(0,1),'calibration':(7,8),'fruit':(0,1)}

def pointwise(x,z):
    x=np.asarray(x,dtype=float);z=np.asarray(z,dtype=float)
    if x.ndim!=1 or x.shape!=z.shape or not x.size or not (np.isfinite(x).all() and np.isfinite(z).all()):
        raise ValueError('Inputs must be equal-length finite nonempty vectors')
    return x+z,x-z,x*z

def zscore(x):
    x=np.asarray(x,dtype=float)
    if len(x)<3 or not np.isfinite(x).all() or np.std(x,ddof=1)==0: raise ValueError('Undefined sample z-score')
    return (x-x.mean())/x.std(ddof=1)

def select_pair(x,axis,m):
    k=m['dataset']; ch=m['channels']; a=np.asarray(axis,dtype=float)
    if k=='fruit' and x.shape[1]==1:
        # Adjacent stored samples only; reject nonpositive or long gaps (heuristic, not session truth).
        dt=np.diff(a); positive=dt[np.isfinite(dt)&(dt>0)]
        threshold=3*np.median(positive) if positive.size else np.nan
        valid=np.isfinite(dt)&(dt>0)&(dt<=threshold)
        return a[1:],x[1:,0],x[:-1,0],valid,ch[0]+' current',ch[0]+' previous','lag_pair',threshold
    i,j=PAIRS[k];u=x[:,i].copy();v=x[:,j].copy(); valid=np.isfinite(a)
    if k=='calibration': valid &= (u>=-1000)&(v>=-1000)
    return a,u,v,valid,ch[i],ch[j],'same_row_pair',np.nan

def compute(u,v,mask):
    u=np.asarray(u,dtype=float);v=np.asarray(v,dtype=float);mask=np.asarray(mask,dtype=bool)&np.isfinite(u)&np.isfinite(v)
    n=int(mask.sum()); cols=np.full((len(u),5),np.nan)
    metrics=dict(n_candidates=len(u),n_valid=n,n_excluded=len(u)-n,rho=np.nan,var_average=np.nan,var_difference=np.nan,identity_error=np.nan,rms_product=np.nan)
    if n<3: return cols,dict(metrics,status='insufficient_pairs')
    try: x=zscore(u[mask]);z=zscore(v[mask])
    except ValueError: return cols,dict(metrics,status='constant_channel')
    added,diff,prod=pointwise(x,z);avg=added/2
    rho=float(np.corrcoef(x,z)[0,1]); va=float(np.var(avg,ddof=1));vd=float(np.var(diff,ddof=1));err=max(abs(va-(1+rho)/2),abs(vd-2*(1-rho)))
    cols[mask]=np.column_stack((x,z,avg,diff,prod))
    return cols,dict(metrics,status='ok',rho=rho,var_average=va,var_difference=vd,identity_error=err,rms_product=float(np.sqrt(np.mean(prod**2))))

def plot_record(path,axis,cols,m,name1,name2,mode):
    unit=m['axis_unit']; xlabel={'s':'Elapsed/source time (s)','V':'Heater voltage (V)','sample':'Stored sample index'}[unit]
    # No connecting line on irregular fruit data or calibration with nonpositive steps.
    style='.' if m['dataset'] in ['fruit','calibration'] else '-'
    fig,axs=plt.subplots(3,1,figsize=(9,6.5),sharex=True,layout='constrained')
    axs[0].plot(axis,cols[:,0],style,ms=2,lw=.8,label=name1);axs[0].plot(axis,cols[:,1],style,ms=2,lw=.8,label=name2);axs[0].legend(fontsize=8);axs[0].set_ylabel('z-score')
    axs[1].plot(axis,cols[:,2],style,ms=2,lw=.8,label='(z1 + z2)/2');axs[1].plot(axis,cols[:,3],style,ms=2,lw=.8,label='z1 - z2');axs[1].legend(fontsize=8);axs[1].set_ylabel('Dimensionless')
    axs[2].plot(axis,cols[:,4],style,ms=2,lw=.8);axs[2].set_ylabel('z1 * z2');axs[2].set_xlabel(xlabel)
    for ax in axs: ax.grid(alpha=.2)
    fig.suptitle(f'{m["dataset"]} | {m["recording_id"]} | {mode}',fontsize=11);fig.savefig(path,dpi=150);plt.close(fig)

def synthetic(out):
    fs=1000;n=np.arange(1000);t=n/fs;x=np.cos(2*np.pi*35*t);z=np.cos(2*np.pi*110*t);s,d,p=pointwise(x,z)
    expected=.5*np.cos(2*np.pi*75*t)+.5*np.cos(2*np.pi*145*t)
    error=float(np.max(np.abs(p-expected)))
    # DFT used as reference validation only; full frequency analysis is stage 6.
    freqs=np.fft.rfftfreq(len(t),1/fs);amp=2*np.abs(np.fft.rfft(p))/len(t);amp[[0,-1]]/=2
    phase=[]
    for phi in [0,np.pi/2,np.pi]:
        y=np.cos(2*np.pi*12*t)+np.cos(2*np.pi*12*t+phi)
        phase.append(dict(phase_rad=phi,predicted_amplitude=2*abs(np.cos(phi/2)),measured_amplitude=float(np.sqrt(2*np.mean(y*y)))))
    pd.DataFrame(phase).to_csv(out/'synthetic_phase.csv',index=False)
    pd.DataFrame(dict(t_s=t,x=x,z=z,added=s,subtracted=d,product=p,expected_product=expected)).to_csv(out/'synthetic_samples.csv',index=False)
    fig,ax=plt.subplots(2,1,figsize=(8,5.5),layout='constrained');ax[0].plot(t[:150],s[:150],label='sum');ax[0].plot(t[:150],p[:150],label='product');ax[0].set(xlabel='Time (s)',ylabel='Amplitude');ax[0].legend();ax[1].plot(freqs,amp);ax[1].set(xlim=(0,200),xlabel='Frequency (Hz)',ylabel='Peak amplitude');fig.suptitle('Synthetic validation | 35 Hz and 110 Hz');fig.savefig(out/'figures'/'synthetic_mixing.png',dpi=150);plt.close(fig)
    return dict(max_product_error=error,amplitude_75Hz=float(amp[75]),amplitude_145Hz=float(amp[145]))

def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--out',type=Path,default=Path(__file__).parent/'output');args=p.parse_args();src=args.input;out=args.out;fig=out/'figures';fig.mkdir(parents=True,exist_ok=True);(out/'examples').mkdir(exist_ok=True)
    manifest=pd.read_csv(src/'manifest.csv',keep_default_na=False);assert manifest.groupby('dataset').size().to_dict()==EXPECTED
    metrics=[];reps={}
    for r in manifest.itertuples(index=False):
        with np.load(src/r.path,allow_pickle=False) as f:x=f['x'];a=f['axis'];m=json.loads(str(f['metadata_json']))
        k=m['dataset'];assert str(r.recording_id)==m['recording_id'] and x.shape==(len(a),len(m['channels']))
        axis,u,v,mask,n1,n2,mode,threshold=select_pair(x,a,m);cols,stat=compute(u,v,mask)
        metrics.append(dict(dataset=k,recording_id=m['recording_id'],label=m['label'],channel1=n1,channel2=n2,mode=mode,axis_unit=m['axis_unit'],max_gap_s=threshold,**stat))
        dest=out/'recordings'/r.path.split('/')[1]/Path(r.path).name;dest.parent.mkdir(parents=True,exist_ok=True)
        np.savez_compressed(dest,axis=axis,values=cols,columns=np.array(['z1','z2','average','difference','product']),metadata_json=json.dumps(dict(dataset=k,recording_id=m['recording_id'],source_record=r.path,mode=mode,channel1=n1,channel2=n2,status=stat['status'],axis_unit=m['axis_unit'])))
        # Verify saved results against computed values for every record.
        with np.load(dest,allow_pickle=False) as f: assert np.array_equal(f['values'],cols,equal_nan=True) and np.array_equal(f['axis'],axis,equal_nan=True)
        group='fruit_lag' if mode=='lag_pair' else k
        if stat['status']=='ok' and (group not in reps or (k=='nh3_h2' and m['recording_id']=='75.0_75.0')):reps[group]=(axis,cols,m,n1,n2,mode)
    df=pd.DataFrame(metrics);df.to_csv(out/'combination_metrics.csv',index=False)
    summary=df.groupby(['dataset','mode'],sort=False).agg(records=('status','size'),processed=('status',lambda x:(x=='ok').sum()),excluded_pairs=('n_excluded','sum'),median_rho=('rho','median'),max_identity_error=('identity_error','max')).reset_index();summary.to_csv(out/'summary.csv',index=False)
    for k,(axis,cols,m,n1,n2,mode) in reps.items():
        plot_record(fig/f'combination_{k}.png',axis,cols,m,n1,n2,mode);pd.DataFrame(np.column_stack((axis,cols)),columns=['axis','z1','z2','average','difference','product']).to_csv(out/'examples'/f'{k}.csv',index=False)
    syn=synthetic(out);maxerr=float(df.identity_error.max());assert maxerr<1e-10 and syn['max_product_error']<1e-10
    info=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,matplotlib=matplotlib.__version__,manifest_sha256=hashlib.sha256((src/'manifest.csv').read_bytes()).hexdigest(),records=len(df),status_counts=df.status.value_counts().to_dict(),max_identity_error=maxerr,synthetic=syn)
    (out/'run_info.json').write_text(json.dumps(info,indent=2));print(summary.to_string(index=False));print(json.dumps(info,indent=2));print('PASS: all 1682 records accounted for; output round-trip verified; variance identities and synthetic mixing verified')
if __name__=='__main__':main()
