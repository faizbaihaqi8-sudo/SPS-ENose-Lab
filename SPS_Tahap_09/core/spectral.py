"""Stage 6: paired raw/MA spectra from stage 5; no interpolation or fabricated fs."""
import argparse,json,platform,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import signal
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def vector(x):
    a=np.asarray(x,complex)
    if a.ndim!=1 or not a.size or not np.isfinite(a).all():raise ValueError('finite nonempty vector required')
    return a

def dft(x):
    a=vector(x);n=len(a);k=np.arange(n)
    return np.exp(-2j*np.pi*np.outer(k,k)/n)@a

def idft(X):return np.conj(dft(np.conj(vector(X))))/len(X)

def fft_radix2(x):
    a=vector(x).copy();n=len(a)
    if n&(n-1):raise ValueError('power of two required')
    j=0
    for i in range(1,n):
        bit=n>>1
        while j&bit:j^=bit;bit>>=1
        j^=bit
        if i<j:a[i],a[j]=a[j],a[i]
    m=2
    while m<=n:
        b=a.reshape(-1,m);u=b[:,:m//2].copy();v=b[:,m//2:].copy()*np.exp(-2j*np.pi*np.arange(m//2)/m)
        b[:,:m//2]=u+v;b[:,m//2:]=u-v;m*=2
    return a

def ifft_radix2(X):return np.conj(fft_radix2(np.conj(vector(X))))/len(X)

def goertzel(x,k):
    a=vector(x);n=len(a)
    if not isinstance(k,(int,np.integer)) or not 0<=k<n:raise ValueError('invalid bin')
    w=2*np.pi*k/n;s1=s2=0j
    for v in a:s0=v+2*np.cos(w)*s1-s2;s2,s1=s1,s0
    return (s1-np.exp(-1j*w)*s2)*np.exp(-1j*w*(n-1))

def spectrum(x,fs=1.,window='hann',nfft=None):
    a=vector(x)
    if np.any(a.imag):raise ValueError('real signal required')
    a=a.real;n=len(a);L=n if nfft is None else nfft
    if not np.isfinite(fs) or fs<=0 or L<n:raise ValueError('invalid fs or nfft')
    w=signal.get_window(window,n,fftbins=True);X=np.fft.rfft(a*w,n=L);amp=np.abs(X)/w.sum();amp[1:]*=2
    if L%2==0:amp[-1]/=2
    return np.fft.rfftfreq(L,1/fs),amp

def longest_pair(raw,ma,segs):
    runs=[]
    for s,e in segs:
        valid=np.isfinite(raw[s:e])&np.isfinite(ma[s:e]);edges=np.diff(np.r_[False,valid,False].astype(int))
        runs.extend((s+i,s+j) for i,j in zip(np.where(edges==1)[0],np.where(edges==-1)[0]))
    return max(runs,key=lambda v:v[1]-v[0],default=(0,0))

def axis_basis(meta,axis):
    k=meta['dataset'];dt=np.diff(axis)
    if k=='staircase' and np.allclose(dt,.2):return 5.,'cycles/V'
    if k=='calibration' and np.allclose(dt,1.,rtol=0,atol=1e-8):return 1.,'Hz'
    fs=meta.get('fs')
    if k!='fruit' and fs is not None and meta['axis_unit']=='s' and np.allclose(dt,1/fs):return float(fs),'Hz'
    return 1.,'cycles/sample'

def psd(x,fs):
    n=min(128,len(x));return signal.welch(x,fs=fs,window='hann',nperseg=n,noverlap=n//2,detrend='constant',scaling='density')

def stft(x,fs,nperseg=128):return signal.stft(x,fs=fs,window='hann',nperseg=nperseg,noverlap=7*nperseg//8,boundary=None,padded=False)

def savefig(fig,path):fig.savefig(path,dpi=155,bbox_inches='tight');plt.close(fig)

def synthetic(out):
    fs=256.;n=256;t=np.arange(n)/fs;x=np.cos(2*np.pi*25.4*t)+.06*np.cos(2*np.pi*65*t)
    fig,ax=plt.subplots(1,2,figsize=(10,3.7),layout='constrained')
    for w in ['boxcar','hann','hamming','blackman']:
        f,A=spectrum(x,fs,w,2048);ax[0].plot(f,20*np.log10(np.maximum(A,1e-8)),label=w)
    for L in [256,2048]:
        f,A=spectrum(x,fs,'boxcar',L);ax[1].plot(f,A,'.-' if L==256 else '-',ms=3,label=f'NFFT={L}')
    ax[0].set(xlim=(10,100),ylim=(-100,5),ylabel='Amplitude (dB)',title='Window & spectral leakage');ax[1].set(xlim=(20,31),ylabel='Amplitude',title='Zero padding: denser grid, same data')
    for a in ax:a.set_xlabel('Frequency (Hz)');a.legend(fontsize=8);a.grid(alpha=.2)
    savefig(fig,out/'figures'/'synthetic_windows.png')
    xx=np.array([1,0,-1,0]);X=dft(xx);return {'dft4_real':X.real.round(12).tolist(),'dft4_imag':X.imag.round(12).tolist(),'energy_time':float(np.sum(xx**2)),'energy_frequency':float(np.sum(abs(X)**2)/4),'df_native_hz':1.,'df_padded_hz':.125}

def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path,help='Stage 5 output folder');p.add_argument('--out',type=Path,default=Path(__file__).parent/'output');args=p.parse_args();out=args.out
    (out/'figures').mkdir(parents=True,exist_ok=True);(out/'examples').mkdir(exist_ok=True)
    rows=[];reps={};maxfft=0.;maxparse=0.;maxinverse=0.
    for path in sorted((args.input/'recordings').glob('*/*.npz')):
        with np.load(path,allow_pickle=False) as z:
            a=z['axis'];raw=z['raw'];ma=z['filtered'][:,0];segs=z['segments'];meta=json.loads(str(z['metadata_json']))
        k=meta['dataset'];group=k if k!='fruit' else ('fruit_nir' if meta['channel'].upper().startswith('NIR') else 'fruit_gas')
        s,e=longest_pair(raw,ma,segs);n=e-s
        row=dict(dataset=k,group=group,recording_id=meta['recording_id'],channel=meta['channel'],n_total=len(raw),start=int(s),stop=int(e),n_paired=int(n),status='short_support' if n<8 else 'ok')
        if n<8:rows.append(row);continue
        fs,unit=axis_basis(meta,a[s:e]);x=raw[s:e];y=ma[s:e];xc=x-x.mean();yc=y-y.mean();L=1<<(int(n)-1).bit_length();pad=np.pad(xc,(0,L-n));X=fft_radix2(pad);ref=np.fft.fft(pad)
        ferr=float(np.max(abs(X-ref))/max(1.,np.max(abs(ref))));inv=float(np.max(abs(ifft_radix2(X)-pad))/max(1.,np.max(abs(pad))));energy=float(np.sum(abs(pad)**2));pe=float(abs(energy-np.sum(abs(X)**2)/L)/max(1.,energy));assert max(ferr,inv,pe)<1e-10
        maxfft=max(maxfft,ferr);maxparse=max(maxparse,pe);maxinverse=max(maxinverse,inv)
        f,A=spectrum(xc,fs);_,B=spectrum(yc,fs);fp,P=psd(x,fs);_,Q=psd(y,fs)
        hi=fp>=fs/4;raw_hi=float(P[hi].sum());smooth_hi=float(Q[hi].sum());ratio=smooth_hi/raw_hi if raw_hi>0 else np.nan
        peak=float(f[1+np.argmax(A[1:])]) if np.any(A[1:]>0) else np.nan
        row.update(axis_basis=unit,rate=fs,df=fs/n,nfft_radix2=L,df_padded=fs/L,welch_nperseg=min(128,int(n)),dominant_bin=peak,upper_band_psd_ratio=ratio,fft_relative_error=ferr,parseval_relative_error=pe,idft_relative_error=inv);rows.append(row)
        dest=out/'spectra'/k/path.name;dest.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(dest,f=f,raw_amplitude=A,ma_amplitude=B,psd_f=fp,raw_psd=P,ma_psd=Q,metadata_json=json.dumps(row))
        if group not in reps or n>reps[group][0]:reps[group]=(n,row,f,A,B,fp,P,Q,a[s:e],x,y)
    df=pd.DataFrame(rows);assert len(df)==1682 and df.dataset.nunique()==8;df.to_csv(out/'spectral_metrics.csv',index=False)
    summary=df.groupby('group').agg(records=('status','size'),processed=('status',lambda s:(s=='ok').sum()),median_n=('n_paired','median'),median_upper_band_ratio=('upper_band_psd_ratio','median')).reset_index();summary.to_csv(out/'summary.csv',index=False)
    for group,(n,r,f,A,B,fp,P,Q,a,x,y) in reps.items():
        fig,axs=plt.subplots(1,2,figsize=(10,3.7),layout='constrained')
        for label,amp,pp in [('Raw',A,P),('MA',B,Q)]:axs[0].plot(f,amp,label=label);axs[1].semilogy(fp,np.maximum(pp,1e-30),label=label)
        axs[0].set(ylabel='Amplitude (file units)',title='Hann, mean removed');axs[1].set(ylabel='PSD (file units² / frequency unit)',title='Welch, matched support')
        for ax in axs:ax.set_xlabel(r['axis_basis']);ax.grid(alpha=.2);ax.legend(fontsize=8)
        fig.suptitle(f'{group} | {r["recording_id"]} | {r["channel"]} | N={n}');savefig(fig,out/'figures'/f'spectrum_{group}.png');pd.DataFrame(dict(frequency=f,raw=A,MA=B)).to_csv(out/'examples'/f'{group}.csv',index=False)
    n,r,f,A,B,fp,P,Q,a,x,y=reps['polymer'];f,t,Z=stft(x-x.mean(),r['rate']);fig,ax=plt.subplots(figsize=(9,4),layout='constrained');im=ax.pcolormesh((a[0]+t)/3600,f*3600,20*np.log10(np.maximum(abs(Z),1e-12)),shading='auto');ax.axhline(1.5,ls='--',color='white',lw=1,label='40 min cycle');ax.set(xlabel='Time (h)',ylabel='Cycles/hour',title='Polymer STFT | Hann 128, overlap 87.5%');ax.legend();fig.colorbar(im,ax=ax,label='Magnitude (dB re 1 file unit)');savefig(fig,out/'figures'/'polymer_stft.png');np.savez_compressed(out/'polymer_stft.npz',frequency_hz=f,time_s=a[0]+t,complex_stft=Z)
    syn=synthetic(out);info=dict(records=len(df),processed=int((df.status=='ok').sum()),skipped=int((df.status!='ok').sum()),groups=df.group.nunique(),figures=len(list((out/'figures').glob('*.png'))),max_fft_relative_error=maxfft,max_parseval_relative_error=maxparse,max_inverse_relative_error=maxinverse,python=platform.python_version(),numpy=np.__version__,reference_stage5_metrics_sha256=hashlib.sha256((args.input/'convolution_metrics.csv').read_bytes()).hexdigest(),synthetic=syn);(out/'run_info.json').write_text(json.dumps(info,indent=2));print(summary.to_string(index=False));print(json.dumps(info,indent=2));print('PASS: all 1682 records accounted for; FFT/IDFT/Parseval validated on eligible support')
if __name__=='__main__':main()
