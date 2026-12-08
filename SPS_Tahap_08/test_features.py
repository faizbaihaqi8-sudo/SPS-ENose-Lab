import numpy as np,pandas as pd
from pathlib import Path
from features import features,smooth,dft_features,clean_cal,fruit_rows,pipeline
from sklearn.linear_model import Ridge
O=Path(__file__).parent/'output'
def test_constant():
 np.testing.assert_allclose(features(np.ones((8,1))*3),[3,0,0,0,0])
def test_linear():
 np.testing.assert_allclose(features(np.arange(5.)[:,None]),[2,4,0,8,1])
def test_multichannel(): assert features(np.ones((8,3))).shape==(15,)
def test_sg_polynomial():
 x=np.arange(21.)[:,None]**2;np.testing.assert_allclose(smooth(x),x,atol=1e-10)
def test_sg_short():np.testing.assert_array_equal(smooth(np.ones((2,1))),np.ones((2,1)))
def test_dft_dc():np.testing.assert_allclose(dft_features(np.ones((64,2)),4),0)
def test_dft_bin():
 x=np.cos(2*np.pi*3*np.arange(64)/64)[:,None];assert np.argmax(dft_features(x,8)[1:])+1==3
def test_cal_gap():
 x=np.ones((6,46));t=np.array([0,1,2,8,9,10]);assert len(clean_cal(x,t))==3
def test_cal_sentinel():
 x=np.ones((6,46));x[2,7]=-5000;assert len(clean_cal(x,np.arange(6)))==3
def test_pipeline_train_only():
 x=np.array([[1.],[3.],[100.]]);p=pipeline(Ridge()).fit(x[:2],[1,2]);assert p.named_steps['standardscaler'].mean_[0]==2

def test_group_separation():
 f=pd.read_csv(O/'folds.csv');assert (f[f.dataset.isin(['beef','fruit'])].group_overlap==0).all()
def test_oof_predictions_unique():
 p=pd.read_csv(O/'classification_predictions.csv');assert not p.duplicated(['dataset','variant','model','id']).any()
def test_regression_counts():
 p=pd.read_csv(O/'regression_predictions.csv');assert (p.groupby(['variant','gas']).size()==35).all()
def test_fruit_audit():
 a=pd.read_csv(O/'fruit_day_audit.csv');p=pd.read_csv(O/'features_fruit_raw.csv');assert set(p.id)==set(a[a.status=='ok'].id);assert (a[a.status=='ok'].sensors==4).all()
def test_polymer_no_invented_labels():
 p=pd.read_csv(O/'features_polymer_raw.csv');assert len(p)==47 and set(p.label)=={'unverified'}
def test_feature_variant_matching():
 for f in O.glob('features_*_raw.csv'):
  a=pd.read_csv(f);b=pd.read_csv(str(f).replace('_raw.csv','_filtered.csv'));assert a.shape==b.shape;assert a[['id','group','label']].equals(b[['id','group','label']]);assert np.isfinite(a.iloc[:,3:].to_numpy()).all() and np.isfinite(b.iloc[:,3:].to_numpy()).all()
