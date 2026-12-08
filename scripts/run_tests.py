"""Run independent stage suites; --full needs local raw and generated data."""
import argparse,sys,subprocess,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--full',action='store_true');a=p.parse_args()
 env=os.environ.copy();env['ENOSE_DATA']=str(ROOT/'SPS_Tahap_02/output');env['SPS_ARCHIVE']=str(ROOT/'Datasets.zip')
 if a.full:
  for f in ['Datasets.zip','SPS_Tahap_02/output/manifest.csv','SPS_Tahap_08/output/folds.csv']:
   if not (ROOT/f).exists():p.error(f'Missing {f}; run pipeline first')
 stages=range(2,10) if a.full else range(3,10)
 for i in stages:
  cmd=[sys.executable,'-m','pytest','-q'];folder=ROOT/f'SPS_Tahap_{i:02}'
  if not a.full and i==8:cmd+=['-k','not group_separation and not oof_predictions_unique and not regression_counts and not fruit_audit and not polymer_no_invented_labels and not feature_variant_matching']
  if not a.full and i==9:cmd+=['-k','not catalog and not dataset and not http']
  print(f'=== Stage {i:02} ===',flush=True);subprocess.run(cmd,cwd=folder,env=env,check=True)
if __name__=='__main__':main()
