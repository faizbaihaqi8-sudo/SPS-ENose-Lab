"""Run: python -m pytest -q. Full corpus checked by loaders.py; these are independent spot checks."""
import io, os, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
import h5py
from loaders import load,save,recording,verify
ROOT=Path(__file__).parent
OUT=ROOT/'output'
ARCH=Path(os.environ.get('SPS_ARCHIVE',str(ROOT.parent/'Datasets.zip')))
M=pd.read_csv(OUT/'manifest.csv')
def first(k):
    row=M[M.dataset==k].iloc[0]; return load(OUT/row.path),row
@pytest.fixture(scope='module')
def z():
    with zipfile.ZipFile(ARCH) as f:yield f

def test_beef(z):
    r,m=first('beef');d=pd.read_excel(io.BytesIO(z.read(m.source)),sheet_name=m.recording_id);np.testing.assert_array_equal(r['x'],d.filter(regex='^MQ').to_numpy());np.testing.assert_array_equal(r['targets']['TVC'],d.TVC);np.testing.assert_array_equal(r['axis'],d.Minute*60)
def test_pork(z):
    r,m=first('pork');d=pd.read_csv(io.BytesIO(z.read(m.source)),header=None);np.testing.assert_array_equal(r['x'],d.to_numpy());assert r['meta']['fs'] is None and r['meta']['label']==Path(m.source).stem.split('_')[0]
def test_nh3_h2(z):
    r,m=first('nh3_h2');d=pd.read_csv(io.BytesIO(z.read(m.source)));g=d.iloc[r['targets']['source_row']];np.testing.assert_array_equal(r['x'],g.filter(regex='^feature ').to_numpy());np.testing.assert_array_equal(r['targets']['Gas_A'],g['Gas A']);assert r['meta']['fs'] is None

def test_explosives(z):
    r,m=first('mixed_explosives');
    with h5py.File(io.BytesIO(z.read(m.source))) as h:np.testing.assert_array_equal(r['x'],h['dataset_1'][0].T)
    assert r['meta']['label']==z.read(r['meta']['details']['label_source']).decode().splitlines()[0]
def test_polymer(z):
    r,m=first('polymer');d=pd.read_excel(io.BytesIO(z.read(m.source)),header=[0,1]);np.testing.assert_array_equal(r['x'],d.to_numpy());assert r['meta']['fs']==1/30

def test_staircase(z):
    r,m=first('staircase');d=pd.read_excel(io.BytesIO(z.read(m.source)),header=None);np.testing.assert_array_equal(r['x'].T.flatten(),d.iloc[0]);np.testing.assert_allclose(r['axis'],np.linspace(2.6,5.4,15));assert r['meta']['fs'] is None

def test_calibration(z):
    r,m=first('calibration');lines=z.read(m.source).decode('utf-8',errors='replace').splitlines();idx=r['targets']['source_line'];expected=np.array([[float(v) for v in lines[i-1].split()[5:51]] for i in idx]);np.testing.assert_array_equal(r['x'],expected)
def test_fruit(z):
    r,m=first('fruit');d=pd.read_csv(io.BytesIO(z.read(m.source)));g=d.iloc[r['targets']['source_row']];expected=np.array([[float(v) for v in s.split(':',1)[1].split(',')] for s in g.value]);np.testing.assert_array_equal(r['x'],expected);assert r['meta']['fs'] is None;np.testing.assert_array_equal(r['targets']['timestamp_utc'],g.created_at.to_numpy())

def test_counts():
    expected={'beef':12,'pork':420,'nh3_h2':35,'mixed_explosives':420,'polymer':1,'staircase':99,'calibration':419,'fruit':276};assert M.groupby('dataset').size().to_dict()==expected;assert M[['dataset','recording_id']].duplicated().sum()==0;assert (M.roundtrip=='PASS').all();assert all((OUT/p).is_file() for p in M.path)
def test_invalid_shape():
    with pytest.raises(AssertionError):recording('t','1','s',[[1,2]],[0],['a'])
def test_invalid_sampling():
    with pytest.raises(AssertionError):recording('t','1','s',[[1],[2],[3]],[0,1,3],['a'],'s',1)
def test_roundtrip_nan(tmp_path):
    r=recording('t','1','s',[[1],[np.nan]],[0,1],['a'],targets={'label':['','x']});p=tmp_path/'r.npz';save(r,p);verify(r,load(p))
