import argparse,json
from pathlib import Path
import pandas as pd
from lab import Lab,calculate
p=argparse.ArgumentParser();p.add_argument('data');a=p.parse_args();lab=Lab(a.data);rows=[]
for i in range(len(lab.manifest)):
    x,t,m=lab.record(i);r=calculate(x[:,0],t,m,m['channels'][0],method='Moving average',m=5)
    rows.append(dict(dataset=m['dataset'],recording=m['recording_id'],channel=m['channels'][0],**r['stats'],frequency_unit=r['unit']))
df=pd.DataFrame(rows);out=Path(__file__).parent/'results';df.to_csv(out/'integration_audit.csv',index=False)
s=df.groupby('dataset').agg(records=('recording','size'),filter_valid=('valid_samples',lambda x:int((x>0).sum())),spectrum_valid=('spectrum_samples',lambda x:int((x>0).sum()))).reset_index();s.to_csv(out/'integration_summary.csv',index=False);print(s.to_string(index=False));print(f'PASS: {len(df)} records loaded and processed with MA5 on first channel (or explicitly empty support)')
