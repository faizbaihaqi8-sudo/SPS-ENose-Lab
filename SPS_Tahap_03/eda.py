"""Stage 3: descriptive EDA on stage-2 NPZ recordings; no data modification.
Run: python eda.py PATH_TO_STAGE2_OUTPUT [--out PATH]
"""
import argparse, json, hashlib, platform
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ORDER=['beef','pork','nh3_h2','mixed_explosives','polymer','staircase','calibration','fruit']
EXPECTED=dict(zip(ORDER,[12,420,35,420,1,99,419,276]))

def read_record(path):
    with np.load(path,allow_pickle=False) as f:
        return f['x'],f['axis'],json.loads(str(f['metadata_json'])),{k[7:]:f[k] for k in f.files if k.startswith('target_')}

def analysis_view(x,meta):
    v=x.copy(); v[~np.isfinite(v)]=np.nan
    if meta['dataset']=='calibration':
        gas=v[:,7:]; gas[gas < -1000]=np.nan
    return v

def correlation(v):
    # Pairwise complete Pearson, no concatenation across recordings.
    return pd.DataFrame(v).corr(min_periods=3).to_numpy()

def step_stats(axis):
    d=np.diff(axis); pos=d[np.isfinite(d)&(d>0)]
    return dict(nonpositive_steps=int(np.sum(d<=0)),nonfinite_steps=int(np.sum(~np.isfinite(d))),positive_step_median=float(np.median(pos)) if len(pos) else np.nan,positive_step_max=float(np.max(pos)) if len(pos) else np.nan,positive_step_min=float(np.min(pos)) if len(pos) else np.nan,positive_steps_not_median=int(np.sum(~np.isclose(pos,np.median(pos)))) if len(pos) else 0)

def describe(raw,valid):
    a=raw[np.isfinite(raw)]; b=valid[np.isfinite(valid)]
    d=dict(n=len(raw),n_finite=len(a),n_analysis=len(b),n_flagged=len(a)-len(b),raw_min=float(a.min()) if len(a) else np.nan,raw_max=float(a.max()) if len(a) else np.nan,raw_mean=float(a.mean()) if len(a) else np.nan)
    if len(b):
        q=np.quantile(b,[.25,.5,.75]); d.update(mean=float(b.mean()),std=float(b.std(ddof=1)) if len(b)>1 else np.nan,rms=float(np.sqrt(np.mean(b*b))),minimum=float(b.min()),maximum=float(b.max()),q25=q[0],median=q[1],q75=q[2],iqr=q[2]-q[0])
    else: d.update({k:np.nan for k in ['mean','std','rms','minimum','maximum','q25','median','q75','iqr']})
    pair=np.isfinite(valid[1:])&np.isfinite(valid[:-1]); dif=np.diff(valid)
    d['repeated_pairs']=int(np.sum(pair & (dif==0)));d['valid_pairs']=int(pair.sum())
    # Robust jump indicator, not an automatic noise/outlier classifier.
    delta=dif[pair]; md=np.median(delta) if len(delta) else np.nan; mad=np.median(np.abs(delta-md)) if len(delta) else np.nan
    d['diff_mad']=mad; d['large_jump_candidates']=int(np.sum(np.abs(delta-md)>6*1.4826*mad)) if np.isfinite(mad) and mad>0 else np.nan
    return d

def axis_view(a,m):
    if m['axis_unit']=='s':
        if m['dataset']=='beef': return a/60,'Time (min)'
        if m['dataset'] in ['polymer','fruit']: return a/3600,'Elapsed time (h)'
        return a,'Time (s)'
    if m['axis_unit']=='V': return a,'Heater voltage (V)'
    return a,'Stored sample index'

def raw_plot(k,r,output):
    x,a,m,t=r; xx,lab=axis_view(a,m)
    idx={'beef':[0,1,2],'pork':[0,1,4],'nh3_h2':[0,7,8],'mixed_explosives':[1,4,6],'polymer':[0,1,7],'staircase':[0,1,2],'calibration':[7,12,27],'fruit':[0,1,2]}[k]; idx=[i for i in idx if i<x.shape[1]]
    fig,axs=plt.subplots(len(idx),1,figsize=(9,5.8),sharex=True,squeeze=False,layout='constrained')
    for ax,i in zip(axs[:,0],idx):
        if k=='fruit':ax.plot(xx,x[:,i],'.',ms=3)
        else:ax.plot(xx,x[:,i],lw=.8)
        ax.set_ylabel(m['channels'][i],fontsize=9);ax.grid(alpha=.2)
    axs[-1,0].set_xlabel(lab);fig.suptitle(f'{k} | raw recording: {m["recording_id"]}',fontsize=13)
    fig.savefig(output,dpi=160);plt.close(fig)

def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--out',type=Path,default=Path(__file__).parent/'output');args=p.parse_args();src=args.input;out=args.out;figs=out/'figures';figs.mkdir(parents=True,exist_ok=True)
    manifest=pd.read_csv(src/'manifest.csv',keep_default_na=False);assert manifest.groupby('dataset').size().to_dict()==EXPECTED
    stats=[]; audit=[]; labels=Counter(); reps={}; corr_sum={};corr_n={}; names={}; mix=[]; calibration_examples=[];fruit_steps=defaultdict(list)
    for row in manifest.itertuples(index=False):
        x,a,m,t=read_record(src/row.path);k=m['dataset'];rid=m['recording_id'];assert x.shape==(len(a),len(m['channels'])) and rid==str(row.recording_id)
        v=analysis_view(x,m); group=k if k!='fruit' else 'fruit_'+m['details']['sensor'];ch=m['channels'];names[group]=ch
        if group not in corr_sum:corr_sum[group]=np.zeros((len(ch),len(ch)));corr_n[group]=np.zeros((len(ch),len(ch)),dtype=int)
        c=correlation(v);ok=np.isfinite(c);corr_sum[group][ok]+=c[ok];corr_n[group][ok]+=1
        for i,name in enumerate(ch):stats.append(dict(dataset=k,group=group,recording_id=rid,channel=name,**describe(x[:,i],v[:,i])))
        ss=step_stats(a);label=m['label'];flag=int(np.sum(x[:,7:] < -1000)) if k=='calibration' else 0
        missing=int(np.sum(t['quality_label']=='')) if k=='fruit' else 0
        audit.append(dict(dataset=k,group=group,recording_id=rid,n_samples=len(a),n_channels=x.shape[1],axis_unit=m['axis_unit'],fs=m['fs'],flagged_gas_values=flag,missing_quality_labels=missing,**ss))
        if k in ['beef','fruit']:
            for name,count in Counter(map(str,t['quality_label'])).items():labels[(k,'stored_rows',name or '<missing>')]+=count
        elif k!='polymer':labels[(k,'recordings',label or '<missing>')]+=1
        if k=='nh3_h2':mix.append((float(t['Gas_A'][0]),float(t['Gas_B'][0])))
        if k=='calibration' and flag:calibration_examples.append((flag,rid,x,a,m,t))
        if k=='fruit':
            d=np.diff(a);fruit_steps[group].extend(d[d>0].tolist())
        if k not in reps:reps[k]=(x,a,m,t)
    s=pd.DataFrame(stats);q=pd.DataFrame(audit);l=pd.DataFrame([dict(dataset=k,count_basis=b,label=n,count=c) for (k,b,n),c in labels.items()]);s.to_csv(out/'channel_statistics.csv',index=False);q.to_csv(out/'recording_quality.csv',index=False);l.to_csv(out/'label_distribution.csv',index=False)
    # Mean of available within-record coefficients, equal recording weights. Keep support counts.
    for group in names:
        n=corr_n[group];c=np.divide(corr_sum[group],n,out=np.full(n.shape,np.nan),where=n>0);ch=names[group]
        pd.DataFrame(c,index=ch,columns=ch).to_csv(out/f'correlation_{group}.csv');pd.DataFrame(n,index=ch,columns=ch).to_csv(out/f'correlation_support_{group}.csv')
        if len(ch)<2:continue
        fig,ax=plt.subplots(figsize=(8,7),layout='constrained');im=ax.imshow(c,vmin=-1,vmax=1,cmap='coolwarm');step=max(1,len(ch)//14);ticks=np.arange(0,len(ch),step);ax.set_xticks(ticks,[ch[i] for i in ticks],rotation=90,fontsize=7);ax.set_yticks(ticks,[ch[i] for i in ticks],fontsize=7);fig.colorbar(im,ax=ax,label='Mean within-record Pearson r');ax.set_title(group+' | correlation (descriptive)');fig.savefig(figs/f'corr_{group}.png',dpi=150);plt.close(fig)
    for k,r in reps.items():raw_plot(k,r,figs/f'raw_{k}.png')
    # Explicit anomaly panels: use full original sequence, not a synthetic sample.
    flag,rid,x,a,m,t=max(calibration_examples,key=lambda x:x[0]);g=x[:,7:];j=int(np.argmax((g < -1000).sum(axis=0)));fig,axs=plt.subplots(2,1,figsize=(9,5.6),layout='constrained');axs[0].plot(a,g[:,j],lw=.8);mask=g[:,j]<-1000;axs[0].scatter(a[mask],g[mask,j],s=5,label='flag < -1000');axs[0].legend();axs[0].set(xlabel='Time (s)',ylabel=m['channels'][7+j],title=f'Calibration | {rid}');axs[1].plot(np.arange(len(a)-1),np.diff(a),lw=.7);axs[1].set(xlabel='Stored step',ylabel='Delta t (s)',title='Timestamp increments (original order)');fig.savefig(figs/'anomaly_calibration.png',dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4.6),layout='constrained');ax.boxplot([np.log10(fruit_steps[k]) for k in sorted(fruit_steps)],tick_labels=[k.replace('fruit_','') for k in sorted(fruit_steps)],showfliers=True);ax.set(ylabel='log10(positive interval in seconds)',title='Fruit | unequal sampling intervals by sensor');ax.grid(axis='y',alpha=.2);fig.savefig(figs/'anomaly_fruit.png',dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,4),layout='constrained');d=q[q.dataset=='pork'].n_samples.value_counts().sort_index();ax.bar(d.index.astype(str),d.values);ax.set(xlabel='Samples per recording',ylabel='Recordings',title='Pork | recording length');fig.savefig(figs/'anomaly_pork.png',dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(6.5,4.5),layout='constrained');a,b=np.array(mix).T;ax.scatter(a,b);ax.set(xlabel='Gas A (source units)',ylabel='Gas B (source units)',title='NH3/H2 | recorded mixture conditions');ax.grid(alpha=.2);fig.savefig(figs/'conditions_nh3_h2.png',dpi=160);plt.close(fig)
    for k in ['beef','pork','mixed_explosives','staircase','calibration','fruit']:
        d=l[l.dataset==k];fig,ax=plt.subplots(figsize=(8,4.4),layout='constrained');ax.barh(d.label,d['count']);ax.set_xlabel(d.count_basis.iloc[0].replace('_',' '));ax.set_title(k+' | source label distribution');fig.savefig(figs/f'labels_{k}.png',dpi=150);plt.close(fig)
    summary=q.groupby('dataset',sort=False).agg(recordings=('recording_id','size'),samples=('n_samples','sum'),nonpositive_steps=('nonpositive_steps','sum'),flagged_gas_values=('flagged_gas_values','sum'),missing_quality_labels=('missing_quality_labels','sum')).reset_index();summary.to_csv(out/'summary.csv',index=False)
    # Verify outputs against input manifest and each other, not a claim of sensor accuracy.
    assert int(summary.samples.sum())==int(manifest.n_samples.sum())==870408
    assert len(s)==int(manifest.n_channels.sum()) and int(s.n.sum())==int((manifest.n_samples*manifest.n_channels).sum())
    assert int(s.n_flagged.sum())==int(q.flagged_gas_values.sum())==107418
    assert int(q.missing_quality_labels.sum())==620 and int(q.nonpositive_steps.sum())==335
    assert len(reps)==8 and all((figs/f'raw_{k}.png').exists() for k in ORDER)
    report={'recordings':len(q),'samples':int(q.n_samples.sum()),'sensor_values':int(s.n.sum()),'channel_record_pairs':len(s),'figures':len(list(figs.glob('*.png'))),'flagged_calibration_values':int(q.flagged_gas_values.sum()),'calibration_records_flagged':int((q.flagged_gas_values>0).sum()),'calibration_records_over_1pct':int(((q.flagged_gas_values/(q.n_samples*39)>.01)&(q.dataset=='calibration')).sum()),'fruit_missing_labels':int(q.missing_quality_labels.sum()),'calibration_nonpositive_steps':int(q.nonpositive_steps.sum()),'correlation_groups':len(names),'manifest_sha256':hashlib.sha256((src/'manifest.csv').read_bytes()).hexdigest(),'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'matplotlib':matplotlib.__version__,'validation':'PASS'}
    (out/'run_info.json').write_text(json.dumps(report,indent=2));print(summary.to_string(index=False));print(json.dumps(report,indent=2));print('PASS: 8 datasets; EDA outputs verified')
if __name__=='__main__':main()
