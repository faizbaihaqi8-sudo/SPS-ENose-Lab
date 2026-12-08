"""Audit tahap 1: hanya membaca arsip asli. Python 3.10+.
Run: python audit_datasets.py /path/to/Datasets.zip
"""
import argparse, csv, hashlib, io, json, platform, zipfile
from pathlib import Path
from collections import Counter
import pandas as pd
import numpy as np
import h5py

KEYS={'beef':'various beef cuts','pork':'pork adulteration','nh3_h2':'NH3H2','mixed_explosives':'Mixed explosives','polymer':'Multi-Task Spiking','staircase':'Staircase thermal','calibration':'Calibration chemicals','fruit':'Fruits and Vegetables'}
def main():
    p=argparse.ArgumentParser(); p.add_argument('archive',type=Path); p.add_argument('--out',type=Path,default=Path(__file__).parent/'results'); a=p.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    z=zipfile.ZipFile(a.archive); entries=z.infolist(); names=[i.filename for i in entries if not i.is_dir() and '__MACOSX' not in i.filename and not any(s.startswith('._') for s in i.filename.split('/'))]; rows=[]; summary={}
    def files(k,ext): return [n for n in names if KEYS[k].lower() in n.lower() and n.lower().endswith(ext)]
    def rd(n,**kw): return pd.read_csv(io.BytesIO(z.read(n)),**kw)
    def xl(n,**kw): return pd.read_excel(io.BytesIO(z.read(n)),**kw)
    def add(k,id,x,source,label='',extra=None):
        x=np.asarray(x,dtype=float); rows.append(dict(dataset=k,recording_id=str(id),source=source,n_samples=x.shape[0],n_channels=x.shape[1],nonfinite=int((~np.isfinite(x)).sum()),label=str(label),notes=json.dumps(extra or {},ensure_ascii=False)))
    # Beef: each sheet is one cut, Minute and targets excluded from sensor matrix.
    k='beef'; n=files(k,'.xlsx')[0]; sh=xl(n,sheet_name=None); summary[k]={'columns':list(next(iter(sh.values())).columns),'sampling_minutes':{s:sorted(np.unique(np.diff(d.Minute)).tolist()) for s,d in sh.items()}}
    for s,d in sh.items(): add(k,s,d.filter(regex='^MQ'),n,extra={'quality_labels':sorted(d.Label.unique().tolist()),'missing_all_columns':int(d.isna().sum().sum())})
    k='pork'; fs=files(k,'.csv'); summary[k]={'file_count':len(fs),'excluded_macos_csv':sum(KEYS[k].lower() in i.filename.lower() and i.filename.lower().endswith('.csv') and i.filename not in names for i in entries)}
    for n in fs:
        d=rd(n,header=None); add(k,Path(n).stem,d,n,Path(n).stem.split('_')[0])
    k='nh3_h2'; n=files(k,'.csv')[0]; d=rd(n); summary[k]={'rows':len(d),'columns':list(d.columns),'condition_labels':int(d.Label.nunique())}
    for (ga,gb),g in d.groupby(['Gas A','Gas B'],sort=False): add(k,f'{ga}_{gb}',g.filter(regex='^feature '),n,f'{ga},{gb}',{'labels':g.Label.unique().tolist()})
    k='mixed_explosives'; n=files(k,'.h5')[0]; lab=z.read(files(k,'.txt')[0]).decode().splitlines();
    with h5py.File(io.BytesIO(z.read(n))) as f: x=f['dataset_1'][:]
    summary[k]={'raw_shape':list(x.shape),'labels':dict(Counter(lab)),'augmented_filename':Path(n).name}; assert len(lab)==len(x)
    for i,(v,l) in enumerate(zip(x,lab)): add(k,i,v.T,n,l)
    k='polymer'; n=files(k,'.xlsx')[0]; d=xl(n,header=[0,1]); add(k,'Raw Data',d,n); summary[k]={'raw_shape':list(d.shape),'channels':[list(map(str,c)) for c in d.columns]}
    k='staircase'; n=next(n for n in files(k,'.xlsx') if Path(n).name=='data.xlsx'); l=next(n for n in files(k,'.xlsx') if Path(n).name=='label.xlsx'); d=xl(n,header=None); labels=xl(l,header=None).iloc[:,0]; assert len(d)==len(labels) and d.shape[1]==450; summary[k]={'raw_shape':list(d.shape),'labels':{str(i):int(v) for i,v in labels.value_counts().items()}}
    for i,v in enumerate(d.to_numpy()): add(k,i,v.reshape(30,15).T,n,labels.iloc[i],{'reshape_assumption':'30 sensor blocks × 15 voltage steps; verify documentation before analysis'})
    # Calibration: each valid data line has 5 leading fields then 46 numeric readings.
    k='calibration'; fs=[n for n in files(k,'.txt') if '/data/dataset/' in n]; rejected=[]
    for n in fs:
        good=[]; bad=0; t=[]
        for line in z.read(n).decode('utf-8',errors='replace').splitlines():
            if not line.strip(): continue
            tok=line.split()
            try:
                if len(tok)<51: raise ValueError('short row')
                v=[float(s) for s in tok[5:51]]; ts=pd.Timestamp(tok[2]+' '+tok[3]); good.append(v); t.append(ts)
            except (ValueError,TypeError,OverflowError): bad+=1
        if not good: rejected.append({'source':n,'bad_lines':bad}); continue
        x=np.asarray(good); dt=np.diff(np.array(t,dtype='datetime64[s]')).astype('timedelta64[s]').astype(float); gas=x[:,7:]; add(k,Path(n).stem,x,n,extra={'bad_lines':bad,'median_dt_s':float(np.median(dt)) if len(dt) else None,'gas_values_below_minus1000':int((gas< -1000).sum()),'gas_values_equal_minus5000':int((gas== -5000).sum())})
    summary[k]={'raw_txt_files':len(fs),'unparsed_files':rejected,'parsed_files':len(fs)-len(rejected)}
    k='fruit'; fs=files(k,'.csv'); miss=0; total=0; objects=set(); invalid_values=0
    for n in fs:
        d=rd(n); d['label']=d['label'] if 'label' in d else (d['level'] if 'level' in d else np.nan); total+=len(d); miss+=int(d.label.isna().sum()); split=d.value.astype(str).str.split(':',n=1,expand=True); d['object']=split[0]; d['reading']=split[1]; commodity=Path(n).parent.name; sensor=Path(n).stem.split('-')[0]
        for oid,g in d.groupby('object',sort=False):
            objects.add((commodity,oid)); vals=[]
            for val in g.reading:
                try: v=[float(s) for s in val.split(',')]; assert len(v)==(6 if sensor=='as7263' else 1)
                except (ValueError,AttributeError,AssertionError): v=[np.nan]*(6 if sensor=='as7263' else 1); invalid_values+=1
                vals.append(v)
            t=pd.to_datetime(g.created_at,utc=True,errors='coerce').sort_values(); dt=t.diff().dt.total_seconds().dropna(); add(k,f'{commodity}/{oid}/{sensor}',vals,n,extra={'missing_labels':int(g.label.isna().sum()),'labels':sorted(g.label.dropna().unique().tolist()),'median_dt_s':float(dt.median()) if len(dt) else None,'max_dt_s':float(dt.max()) if len(dt) else None})
    summary[k]={'csv_files':len(fs),'rows':total,'objects':len(objects),'missing_labels':miss,'invalid_value_rows':invalid_values}
    df=pd.DataFrame(rows); df.to_csv(a.out/'recording_audit.csv',index=False)
    for k,g in df.groupby('dataset',sort=False): summary[k].update({'recordings':len(g),'samples_total':int(g.n_samples.sum()),'sample_lengths':{str(i):int(v) for i,v in g.n_samples.value_counts().sort_index().items()},'channel_counts':{str(i):int(v) for i,v in g.n_channels.value_counts().items()},'nonfinite_sensor_values':int(g.nonfinite.sum())})
    with a.archive.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest() if hasattr(hashlib,'file_digest') else hashlib.sha256(f.read()).hexdigest()
    info={'archive':{'entries':len(entries),'bytes':a.archive.stat().st_size,'sha256':sha},'environment':{'python':platform.python_version(),'pandas':pd.__version__,'numpy':np.__version__,'h5py':h5py.__version__},'datasets':summary}; (a.out/'audit_summary.json').write_text(json.dumps(info,indent=2,ensure_ascii=False),encoding='utf-8')
    with (a.out/'archive_inventory.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['path','bytes_uncompressed','bytes_compressed','is_directory','primary_candidate']); w.writerows((i.filename,i.file_size,i.compress_size,i.is_dir(),i.filename in names) for i in entries)
    print(df.groupby('dataset').agg(recordings=('recording_id','size'),samples=('n_samples','sum'),nonfinite=('nonfinite','sum')).to_string()); print('Audit selesai:',a.out)
if __name__=='__main__': main()
