"""Read all eight datasets directly from the source archive; preserve raw values."""
import argparse, io, json, re, zipfile, hashlib
from pathlib import Path
from collections import Counter
import numpy as np
import pandas as pd
import h5py
KEYS={'beef':'various beef cuts','pork':'pork adulteration','nh3_h2':'NH3H2','mixed_explosives':'Mixed explosives','polymer':'Multi-Task Spiking','staircase':'Staircase thermal','calibration':'Calibration chemicals','fruit':'Fruits and Vegetables'}
def recording(k,id,src,x,axis,ch,unit='sample',fs=None,label='',meta=None,targets=None):
    x=np.asarray(x,dtype='float64');axis=np.asarray(axis,dtype='float64'); targets={k:np.asarray(v) for k,v in (targets or {}).items()}
    assert x.ndim==2 and x.shape==(len(axis),len(ch)) and len(set(ch))==len(ch)
    assert all(len(v)==len(axis) for v in targets.values())
    if fs is not None: assert unit=='s' and fs>0 and np.allclose(np.diff(axis),1/fs)
    return {'x':x,'axis':axis,'meta':dict(dataset=k,recording_id=str(id),source=src,channels=list(ch),axis_unit=unit,fs=fs,label=str(label),details=meta or {}),'targets':targets}
def recordings(archive):
    with zipfile.ZipFile(archive) as z:
        names=sorted(n for n in z.namelist() if not n.endswith('/') and '__MACOSX' not in n and not any(p.startswith('._') for p in n.split('/')))
        def files(k,e):return [n for n in names if KEYS[k].lower() in n.lower() and n.lower().endswith(e)]
        def rd(n,**kw):return pd.read_csv(io.BytesIO(z.read(n)),**kw)
        def xl(n,**kw):return pd.read_excel(io.BytesIO(z.read(n)),**kw)
        k='beef';n=files(k,'.xlsx')[0]
        for s,d in xl(n,sheet_name=None).items():
            v=d.filter(regex='^MQ');yield recording(k,s,n,v,d.Minute*60,v.columns,'s',1/60,meta={'axis':'Minute * 60; original origin','sensor_unit':'file units'},targets={'TVC':d.TVC,'quality_label':d.Label})
        k='pork'
        for n in files(k,'.csv'):
            d=rd(n,header=None);id=Path(n).stem;yield recording(k,id,n,d,np.arange(len(d)),['MQ2','MQ4','MQ6','MQ9','MQ135','MQ136','MQ137','MQ138','temperature','RH'],label=id.split('_')[0],meta={'sampling':'unknown; module 2 s for 60 samples conflicts with archive documentation','nominal_fs_module':0.5 if len(d)==60 else None,'label':'raw S code; composition direction disputed'})
        k='nh3_h2';n=files(k,'.csv')[0];d=rd(n)
        for (a,b),g in d.groupby(['Gas A','Gas B'],sort=False):
            v=g.filter(regex='^feature ');yield recording(k,f'{a}_{b}',n,v,np.arange(len(g)),v.columns,label=g.Label.iloc[0],meta={'concentration_unit':'undocumented','sensor_unit':'normalized response'},targets={'source_row':g.index,'Gas_A':g['Gas A'],'Gas_B':g['Gas B'],'class_label':g.Label})
        k='mixed_explosives';n=files(k,'.h5')[0];l=files(k,'.txt')[0];labels=z.read(l).decode().splitlines()
        with h5py.File(io.BytesIO(z.read(n))) as f:x=f['dataset_1'][:]
        assert len(x)==len(labels)
        for i,(v,y) in enumerate(zip(x,labels)):yield recording(k,i,n,v.T,np.arange(v.shape[1]),['temperature']+[f'MOX{j}' for j in range(1,7)],'s',1.0,y,{'label_source':l,'sampling':'module 1 s','augmented':True,'independent_group':'unknown'})
        k='polymer';n=files(k,'.xlsx')[0];d=xl(n,header=[0,1]);yield recording(k,'Raw Data',n,d,np.arange(len(d))*30,[' / '.join(map(str,c)) for c in d.columns],'s',1/30,meta={'sensor_unit':'ohm','sampling':'source document','cycle_labels':'not assigned'})
        k='staircase';n=next(n for n in files(k,'.xlsx') if Path(n).name=='data.xlsx');l=next(n for n in files(k,'.xlsx') if Path(n).name=='label.xlsx');d=xl(n,header=None);labels=xl(l,header=None).iloc[:,0];assert d.shape==(len(labels),450)
        for i,v in enumerate(d.to_numpy()):yield recording(k,i,n,v.reshape(30,15).T,np.arange(15)*.2+2.6,[f'MOS{j}' for j in range(1,31)],'V',None,labels.iloc[i],{'label_source':l,'axis_step_V':.2,'reshape':'source documentation: 30 blocks of 15 voltages'})
        k='calibration'
        for n in [n for n in files(k,'.txt') if '/data/dataset/' in n]:
            vals=[];times=[];lines=[];bad=[]
            for i,line in enumerate(z.read(n).decode('utf-8',errors='replace').splitlines(),1):
                if not line.strip():continue
                t=line.split()
                try:
                    if len(t)<51:raise ValueError('short row')
                    v=[float(s) for s in t[5:51]]; ts=pd.Timestamp(t[2]+' '+t[3]);
                    if pd.isna(ts):raise ValueError('NaT')
                except (ValueError,TypeError,OverflowError):bad.append(i);continue
                vals.append(v);times.append(ts);lines.append(i)
            if not vals:raise ValueError(n)
            axis=(pd.DatetimeIndex(times)-times[0]).total_seconds().to_numpy();dt=np.diff(axis);fs=1.0 if len(dt) and np.all(dt==1) else None;id=Path(n).stem;m=re.fullmatch(r'(\d{8})-(.+?)-([\d.]+)ppm-(.+)',id)
            meta={'nominal_fs':1.0,'timestamp_start':str(times[0]),'timezone':'unknown','bad_source_lines':bad,'batch_folder':Path(n).parent.name,'sentinels_preserved':True}
            if m:meta.update(date_code=m[1],chemical_code=m[2],concentration_ppm_filename=float(m[3]),replicate_code=m[4])
            yield recording(k,id,n,vals,axis,[f'ENV{j:02}' for j in range(1,8)]+[f'G{j:02}' for j in range(1,40)],'s',fs,meta.get('chemical_code',''),meta,{'source_line':lines})
        k='fruit'
        for n in files(k,'.csv'):
            d=rd(n); lc='label' if 'label' in d else 'level' if 'level' in d else None;d['target_label']=d[lc] if lc else '';s=d.value.astype(str).str.split(':',n=1,expand=True);d['object']=s[0];d['reading']=s[1];d['source_row']=d.index;d['timestamp']=pd.to_datetime(d.created_at,utc=True,errors='coerce');commodity=Path(n).parent.name;sensor=Path(n).stem.split('-')[0];width=6 if sensor=='as7263' else 1
            for oid,g in d.groupby('object',sort=False):
                g=g.sort_values('timestamp',kind='stable');vals=[];invalid=[]
                for row,v in zip(g.source_row,g.reading):
                    try:
                        v=[float(s) for s in v.split(',')];assert len(v)==width
                    except (ValueError,AttributeError,AssertionError):v=[np.nan]*width;invalid.append(int(row))
                    vals.append(v)
                start=g.timestamp.min();axis=(g.timestamp-start).dt.total_seconds().to_numpy();yield recording(k,f'{commodity}/{oid}/{sensor}',n,vals,axis,[f'NIR{i}' for i in range(1,7)] if width==6 else [sensor],'s',None,meta={'commodity':commodity,'object':str(oid),'sensor':sensor,'timestamp_start_utc':str(start),'sampling':'irregular','label_column':lc,'invalid_value_rows':invalid},targets={'source_row':g.source_row,'quality_label':g.target_label.fillna('').astype(str).to_numpy(dtype=str),'timestamp_utc':g.created_at.astype(str).to_numpy(dtype=str)})
def save(r,p):
    p.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(p,x=r['x'],axis=r['axis'],metadata_json=np.array(json.dumps(r['meta'],ensure_ascii=False)),**{'target_'+k:v for k,v in r['targets'].items()})
def load(p):
    with np.load(p,allow_pickle=False) as f:return dict(x=f['x'],axis=f['axis'],meta=json.loads(str(f['metadata_json'])),targets={k[7:]:f[k] for k in f.files if k.startswith('target_')})
def export_csv(r,p):
    p.parent.mkdir(parents=True,exist_ok=True);d=pd.DataFrame(r['x'],columns=r['meta']['channels']);d.insert(0,'axis_'+r['meta']['axis_unit'],r['axis'])
    for k,v in r['targets'].items():d['target_'+k]=v
    d.to_csv(p,index=False)
def verify(r,s):
    assert r['meta']==s['meta'] and r['targets'].keys()==s['targets'].keys();np.testing.assert_array_equal(r['x'],s['x']);np.testing.assert_array_equal(r['axis'],s['axis'])
    for k in r['targets']:np.testing.assert_array_equal(r['targets'][k],s['targets'][k])
def main():
    p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('--out',type=Path,default=Path(__file__).parent/'output');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);rows=[];counts=Counter();seen=set()
    for r in recordings(a.archive):
        m=r['meta'];k=m['dataset'];key=(k,m['recording_id']);assert key not in seen;seen.add(key);counts[k]+=1;rel=Path('recordings')/k/f'{counts[k]:04d}.npz';save(r,a.out/rel);verify(r,load(a.out/rel));x=r['x'];axis=r['axis'];dt=np.diff(axis)
        if counts[k]==1:export_csv(r,a.out/'examples'/f'{k}.csv')
        rows.append(dict(dataset=k,recording_id=m['recording_id'],path=rel.as_posix(),source=m['source'],n_samples=len(axis),n_channels=x.shape[1],axis_unit=m['axis_unit'],fs=m['fs'],label=m['label'],nonfinite=int((~np.isfinite(x)).sum()),nonfinite_axis=int((~np.isfinite(axis)).sum()),nonpositive_step=int((dt<=0).sum()),bad_source_lines=len(m['details'].get('bad_source_lines',[])),missing_quality_labels=int(np.sum(r['targets']['quality_label']=='')) if k=='fruit' else 0,gas_below_minus1000=int((x[:,7:]< -1000).sum()) if k=='calibration' else 0,roundtrip='PASS'))
    d=pd.DataFrame(rows);d.to_csv(a.out/'manifest.csv',index=False);s=d.groupby('dataset',sort=False).agg(recordings=('recording_id','size'),samples=('n_samples','sum'),nonfinite=('nonfinite','sum'),known_fs=('fs','count'),nonfinite_axis=('nonfinite_axis','sum'),nonpositive_steps=('nonpositive_step','sum'),bad_source_lines=('bad_source_lines','sum'),missing_quality_labels=('missing_quality_labels','sum'),gas_below_minus1000=('gas_below_minus1000','sum')).reset_index();s.to_csv(a.out/'summary.csv',index=False)
    with a.archive.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    (a.out/'run_info.json').write_text(json.dumps(dict(archive_sha256=sha,recordings=len(d),roundtrip_pass=len(d),numpy=np.__version__,pandas=pd.__version__,h5py=h5py.__version__),indent=2));print(s.to_string(index=False));print(f'PASS: {len(d)} recordings; exact array round-trip; output: {a.out}')
if __name__=='__main__':main()
