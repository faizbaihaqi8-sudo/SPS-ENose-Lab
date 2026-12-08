"""Regenerate the full analysis locally; no raw data is included in Git."""
from pathlib import Path
import argparse, subprocess, sys, shutil
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,default=ROOT/'Datasets.zip');p.add_argument('--from-stage',type=int,choices=range(1,10),default=1);p.add_argument('--to-stage',type=int,choices=range(1,10),default=9);a=p.parse_args()
 archive=a.archive.resolve();data=ROOT/'SPS_Tahap_02/output';conv=ROOT/'SPS_Tahap_05/output'
 if a.from_stage>a.to_stage:p.error('from-stage must not exceed to-stage')
 if a.from_stage<=2 and not archive.is_file():p.error('Provide authorized Datasets.zip with --archive')
 stages=[('audit_datasets.py',archive),('loaders.py',archive),('eda.py',data),('signal_combination.py',data),('convolution.py',data),('spectral.py',conv),('digital_filtering.py',data),('features.py',data),('audit_integration.py',data)]
 for i in range(a.from_stage,a.to_stage+1):
  script,source=stages[i-1];folder=ROOT/f'SPS_Tahap_{i:02}'
  if not source.exists():raise SystemExit(f'Missing input: {source}. Run earlier stage first.')
  print(f'=== Stage {i:02}: {script} ===',flush=True)
  subprocess.run([sys.executable,str(folder/script),str(source)],cwd=folder,check=True)
  if i==8:shutil.copy2(folder/'output/metrics.csv',ROOT/'SPS_Tahap_09/results/model_metrics.csv')
if __name__=='__main__':main()
