"""Stage 8: reproducible exploratory features and grouped validation, not production models."""
import argparse,json,platform
from pathlib import Path
from collections import defaultdict
import numpy as np,pandas as pd
from scipy.signal import savgol_filter
from scipy.integrate import trapezoid
from sklearn.model_selection import StratifiedKFold,GroupKFold,LeaveOneOut,LeaveOneGroupOut
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.neighbors import KNeighborsClassifier
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.linear_model import Ridge
from sklearn.decomposition import PCA
from sklearn.metrics import accuracy_score,balanced_accuracy_score,confusion_matrix,r2_score,mean_squared_error,silhouette_score
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
SEED=29
NAMES=['mean','max_delta','min_delta','area_index','max_slope_index']
def load(p):
 with np.load(p,allow_pickle=False) as f:return f['x'],f['axis'],json.loads(str(f['metadata_json'])),{k[7:]:f[k] for k in f.files if k.startswith('target_')}
def features(x):
 x=np.asarray(x,float); n=len(x); base=np.mean(x[:max(1,n//10)],axis=0); v=x-base
 return np.stack([x.mean(0),v.max(0),v.min(0),trapezoid(v,axis=0),np.diff(v,axis=0).max(0) if n>1 else np.zeros(x.shape[1])],axis=1).ravel()
def dft_features(x,K):
 v=x-x[:max(1,len(x)//10)].mean(0); a=np.abs(np.fft.rfft(v,axis=0))/len(v)
 if len(a)<K:raise ValueError("insufficient bins")
 return a[:K].T.ravel()
def smooth(x,w=11):
 w=min(w,len(x) if len(x)%2 else len(x)-1)
 return savgol_filter(x,w,2,axis=0,mode='interp') if w>=3 else x.copy()
def clean_cal(x,t):
 # no repair across invalid timestamps or sentinel: use only longest contiguous valid 1-s segment.
 x=x[:,7:]; valid=np.isfinite(x).all(1)&(x>=-1000).all(1)&np.isfinite(t); runs=[];start=None
 for i,ok in enumerate(valid):
  if start is not None and (not ok or (i>0 and t[i]-t[i-1]!=1)):runs.append((start,i));start=None
  if ok and start is None:start=i
 if start is not None:runs.append((start,len(x)))
 if not runs:return x[:0]
 a,b=max(runs,key=lambda r:r[1]-r[0]);return x[a:b]
def pipeline(model):return make_pipeline(SimpleImputer(strategy='median'),StandardScaler(),model)
def eval_class(rows,k,mode,out,metrics,preds,folds,models=('knn','lda'),scope='exploratory'):
 if not rows:return
 y=np.array([r['label'] for r in rows],str);g=np.array([r['group'] for r in rows]); ids=[r['id'] for r in rows]
 if mode=='group': splits=list(GroupKFold(n_splits=min(5,len(set(g)))).split(y,y,g))
 elif mode=='loco':splits=list(LeaveOneGroupOut().split(y,y,g))
 elif mode=='stratified':splits=list(StratifiedKFold(5,shuffle=True,random_state=SEED).split(y,y))
 else: raise ValueError(mode)
 for variant in ['raw','filtered']:
  X=np.stack([r[variant] for r in rows]);
  for model in models:
   p=np.full(len(y),'',dtype=object); scores=[]
   for i,(tr,te) in enumerate(splits):
    if mode in ('group','loco'):assert not set(g[tr])&set(g[te])
    estimator=pipeline(KNeighborsClassifier(n_neighbors=min(5,len(tr))) if model=='knn' else LinearDiscriminantAnalysis(solver='lsqr',shrinkage='auto'))
    estimator.fit(X[tr],y[tr]); p[te]=estimator.predict(X[te]);a=accuracy_score(y[te],p[te]);scores.append(a)
    folds.append(dict(dataset=k,variant=variant,model=model,fold=i,train=len(tr),test=len(te),accuracy=a,group_overlap=len(set(g[tr])&set(g[te]))))
   metrics.append(dict(dataset=k,variant=variant,model=model,validation=mode,scope=scope,n=len(y),accuracy=accuracy_score(y,p),balanced_accuracy=balanced_accuracy_score(y,p),fold_mean=np.mean(scores),fold_sd=np.std(scores,ddof=1)))
   preds.extend(dict(dataset=k,variant=variant,model=model,id=a,group=b,true=c,pred=d) for a,b,c,d in zip(ids,g,y,p))
   if model=='knn':
    labels=sorted(set(y)); cm=confusion_matrix(y,p,labels=labels);fig,ax=plt.subplots(figsize=(6,5));im=ax.imshow(cm,cmap='Blues');ax.set(xticks=range(len(labels)),yticks=range(len(labels)),xticklabels=labels,yticklabels=labels,xlabel='Predicted',ylabel='True',title=f'{k}: {variant}, k-NN');ax.tick_params(axis='x',rotation=65);fig.colorbar(im,ax=ax);fig.tight_layout();fig.savefig(out/'figures'/f'cm_{k}_{variant}.png',dpi=130);plt.close(fig)
def pair(rid,group,label,x,w=11):return dict(id=rid,group=group,label=str(label),raw=features(x),filtered=features(smooth(x,w)))
def fruit_rows(fruit):
 # same object + UTC day; aggregate each sensor independently; labels used ONLY as target consistency check
 days=defaultdict(dict)
 for x,t,m,a in fruit:
  det=m['details']; obj=det['commodity']+'/'+det['object'];sensor=det['sensor']; dates=pd.to_datetime(a['timestamp_utc'],utc=True,errors='coerce').strftime('%Y-%m-%d')
  for day in sorted(set(dates.dropna())):
   idx=np.asarray(dates==day); v=x[idx];lab=np.array(a['quality_label'][idx],str);labs={l.strip().lower() for l in lab if l.strip()};
   if not np.isfinite(v).all():continue
   days[obj,day][sensor]=(v,labs)
 rows=[];audit=[]; sensors=['as7263','mq135','mq4','tgs2602']
 for (obj,day),parts in sorted(days.items()):
  labs=set().union(*(s[1] for s in parts.values()));reason='ok'
  if set(parts)!=set(sensors):reason='missing_sensor'
  elif len(labs)!=1 or not labs.issubset({'unripe','ripe','rotten'}):reason='ambiguous_or_missing_label'
  audit.append(dict(id=obj+'/'+day,group=obj,sensors=len(parts),labels='|'.join(sorted(labs)),status=reason))
  if reason!='ok':continue
  raw=[];filt=[]
  for s in sensors:
   v=parts[s][0];raw.extend(v.mean(0));filt.extend(np.median(v,axis=0))
  rows.append(dict(id=obj+'/'+day,group=obj,label=next(iter(labs)),raw=np.array(raw),filtered=np.array(filt)))
 return rows,audit
def main():
 ap=argparse.ArgumentParser();ap.add_argument('standardized',type=Path);ap.add_argument('--out',type=Path,default=Path(__file__).parent/'output');a=ap.parse_args();out=a.out; (out/'figures').mkdir(parents=True,exist_ok=True)
 manifest=pd.read_csv(a.standardized/'manifest.csv'); rows=defaultdict(list); fruit=[]; excluded=[]; polymer=[]; nh=[]
 for r in manifest.itertuples():
  x,t,m,targets=load(a.standardized/r.path);k=m['dataset'];rid=m['recording_id'];label=m['label']
  if k=='fruit':fruit.append((x,t,m,targets));continue
  if k=='polymer':
   for j in range(0,len(x)-79,80):polymer.append(pair(f'candidate_{j//80+1}',rid,'unverified',x[j:j+80],9))
   excluded.append(dict(dataset=k,id=rid,reason=f'{len(x)%80} trailing samples; no verified cycle labels or phase alignment'));continue
  if k=='beef':
   for j in range(0,len(x)-29,30):
    y=targets['quality_label'][j:j+30];u,c=np.unique(y,return_counts=True);rows[k].append(pair(f'{rid}:{j}',rid,u[c.argmax()],x[j:j+30],15))
  elif k=='nh3_h2':
   def nf(v):return np.r_[np.log1p(np.max(np.abs(v),axis=0)),trapezoid(v,axis=0)]
   nh.append(dict(id=rid,group=rid,label=rid,raw=nf(x),filtered=nf(smooth(x,21)),target=[float(targets['Gas_A'][0]),float(targets['Gas_B'][0])]))
  elif k=='calibration':
   batch=m['details'].get('date_code','')[:6];v=clean_cal(x,t)
   if len(v)<21 or not label:excluded.append(dict(dataset=k,id=rid,reason='short contiguous valid segment or missing label'));continue
   z=pair(rid,rid,label,v,11);z['batch']=batch;rows[k].append(z)
  else:
   if k=='mixed_explosives':x=x[:,1:];w=9
   elif k=='pork':x=x[:,:8];w=11
   else:w=5
   rows[k].append(pair(rid,rid,label,x,w))
   if k in ('pork','mixed_explosives'):
    K=16 if k=='pork' else 32
    rows[k+'_dft'].append(dict(id=rid,group=rid,label=label,raw=dft_features(x,K),filtered=dft_features(smooth(x,w),K)))
 rows['fruit'],audit=fruit_rows(fruit);pd.DataFrame(audit).to_csv(out/'fruit_day_audit.csv',index=False)
 rows['polymer']=polymer;rows['nh3_h2']=nh
 # serialize features (no target-derived features)
 for k,rs in rows.items():
  if not rs:continue
  for variant in ['raw','filtered']:
   z=pd.DataFrame(np.stack([r[variant] for r in rs]));z.columns=[f'f{i:03d}' for i in range(z.shape[1])];z.insert(0,'label',[r['label'] for r in rs]);z.insert(0,'group',[r['group'] for r in rs]);z.insert(0,'id',[r['id'] for r in rs]);z.to_csv(out/f'features_{k}_{variant}.csv',index=False)
 metrics=[];preds=[];folds=[]
 for k,mode,scope in [('beef','loco','held-out cut; 30-sample blocks'),('pork','stratified','record-level; source grouping unknown'),('mixed_explosives','stratified','augmented; descriptive only, possible leakage'),('staircase','stratified','record-level; source grouping unknown'),('fruit','group','held-out object; UTC-day fusion'),('pork_dft','stratified','16 bins/channel; group unknown'),('mixed_explosives_dft','stratified','32 bins/channel; augmented, descriptive only')]:
  eval_class(rows[k],k,mode,out,metrics,preds,folds,scope=scope)
 # Calibration: stratification in main batch only; external batch shared classes, no tuning on target
 cal=rows['calibration'];b1=[r for r in cal if r['batch']=='202112'];b2=[r for r in cal if r['batch']=='202204'];
 # restrict rare classes for 5fold, explicit accounting
 c=pd.Series([r['label'] for r in b1]).value_counts();b1cv=[r for r in b1 if c[r['label']]>=5]
 eval_class(b1cv,'calibration_dec','stratified',out,metrics,preds,folds,scope='within December batch; record-level')
 shared=set(r['label'] for r in b1)&set(r['label'] for r in b2);tr=[r for r in b1 if r['label'] in shared];te=[r for r in b2 if r['label'] in shared]
 for v in ['raw','filtered']:
  X=np.stack([r[v] for r in tr]);Y=[r['label'] for r in tr];T=np.stack([r[v] for r in te]);y=[r['label'] for r in te];p=pipeline(LinearDiscriminantAnalysis(solver='lsqr',shrinkage='auto')).fit(X,Y).predict(T)
  metrics.append(dict(dataset='calibration_cross_batch',variant=v,model='lda',validation='Dec→Apr',scope=f'{len(shared)} shared classes; train={len(tr)}',n=len(te),accuracy=accuracy_score(y,p),balanced_accuracy=balanced_accuracy_score(y,p)))
  preds.extend(dict(dataset='calibration_cross_batch',variant=v,model='lda',id=r['id'],group=r['group'],true=t,pred=q) for r,t,q in zip(te,y,p))
 # descriptive between-batch silhouette, not a drift correction or predictive score
 calplot=tr+te; X=StandardScaler().fit_transform(np.stack([r['raw'] for r in calplot])); pc=PCA(n_components=2).fit_transform(X); bs=np.array([r['batch'] for r in calplot]); ys=np.array([r['label'] for r in calplot]); si=[]
 for label in sorted(shared):
  mask=ys==label
  if mask.sum()>2 and len(set(bs[mask]))==2:si.append(dict(chemical=label,n=int(mask.sum()),silhouette_batch=silhouette_score(X[mask],bs[mask])))
 pd.DataFrame(si).to_csv(out/'calibration_batch_silhouette.csv',index=False)
 fig,ax=plt.subplots(figsize=(6,4))
 for batch in sorted(set(bs)):ax.scatter(*pc[bs==batch].T,s=13,alpha=.6,label=batch)
 ax.set(title='Calibration: descriptive PCA by batch',xlabel='PC1',ylabel='PC2');ax.legend();fig.tight_layout();fig.savefig(out/'figures'/'pca_calibration_batch.png',dpi=130);plt.close(fig)
 # NH3/H2 regression, leave-one-mixture-out; units not documented
 target=np.array([r['target'] for r in nh]);reg=[]
 for v in ['raw','filtered']:
  X=np.stack([r[v] for r in nh]);p=np.empty_like(target)
  for tr,te in LeaveOneOut().split(X):p[te]=pipeline(Ridge(alpha=1.)).fit(X[tr],target[tr]).predict(X[te])
  for j,name in enumerate(['Gas_A','Gas_B']):
   metrics.append(dict(dataset='nh3_h2',variant=v,model='ridge_'+name,validation='LOO mixture',scope='concentration units undocumented',n=len(target),r2=r2_score(target[:,j],p[:,j]),rmse=mean_squared_error(target[:,j],p[:,j])**.5))
   reg.extend(dict(variant=v,gas=name,id=r['id'],true=t,pred=q) for r,t,q in zip(nh,target[:,j],p[:,j]))
 pd.DataFrame(reg).to_csv(out/'regression_predictions.csv',index=False);pd.DataFrame(metrics).to_csv(out/'metrics.csv',index=False);pd.DataFrame(preds).to_csv(out/'classification_predictions.csv',index=False);pd.DataFrame(folds).to_csv(out/'folds.csv',index=False);pd.DataFrame(excluded).to_csv(out/'exclusions.csv',index=False)
 # descriptive PCA (fit all records only for visualization, not used by prediction)
 for k in ['pork','staircase','polymer','fruit']:
  rs=rows[k];X=np.stack([r['filtered'] for r in rs]);P=PCA(n_components=2).fit_transform(StandardScaler().fit_transform(X));lab=np.array([r['label'] for r in rs]);fig,ax=plt.subplots(figsize=(6,4));
  for l in sorted(set(lab)): ax.scatter(*P[lab==l].T,s=12,label=l,alpha=.7)
  ax.set(title=f'{k}: descriptive PCA (not validation)',xlabel='PC1',ylabel='PC2');ax.legend(fontsize=7,ncol=2);fig.tight_layout();fig.savefig(out/'figures'/f'pca_{k}.png',dpi=130);plt.close(fig)
 rd=pd.DataFrame(reg);fig,axs=plt.subplots(1,2,figsize=(9,4));
 for ax,(gas,g) in zip(axs,rd.groupby('gas')):
  for v,h in g.groupby('variant'):ax.scatter(h.true,h.pred,label=v,s=20)
  lo=g.true.min();hi=g.true.max();ax.plot([lo,hi],[lo,hi],'k--');ax.set(title=gas,xlabel='Recorded target (file units)',ylabel='Prediction');ax.legend()
 fig.tight_layout();fig.savefig(out/'figures'/'nh3_regression.png',dpi=130);plt.close(fig)
 # Paired out-of-fold k-NN accuracy plot (same scope within each dataset)
 comp=pd.DataFrame(metrics);comp=comp[(comp.model=='knn')&(~comp.dataset.str.endswith('_dft'))].pivot(index='dataset',columns='variant',values='accuracy')*100
 ax=comp[['raw','filtered']].plot(kind='bar',figsize=(10,4));ax.set(ylabel='OOF accuracy (%)',title='k-NN: raw vs processed (different validation scopes)',ylim=(0,105));plt.xticks(rotation=20,ha='right');plt.tight_layout();plt.savefig(out/'figures'/'comparison_knn.png',dpi=150);plt.close()
 info=dict(records=len(manifest),feature_rows={k:len(v) for k,v in rows.items()},fruit_days=len(audit),fruit_groups=len(set(r['group'] for r in rows['fruit'])),calibration_batches=dict(pd.Series([r['batch'] for r in cal]).value_counts()),calibration_cv=len(b1cv),calibration_cross_train=len([r for r in b1 if r['label'] in shared]),calibration_cross_test=len([r for r in b2 if r['label'] in shared]),polymer_candidates=len(polymer),excluded=len(excluded),python=platform.python_version())
 (out/'summary.json').write_text(json.dumps(info,indent=2,default=int));print(json.dumps(info,indent=2,default=int));print(pd.DataFrame(metrics).round(4).to_string(index=False))
if __name__=='__main__':main()
