import numpy as np
from eda import analysis_view,correlation,step_stats,describe,axis_view

def test_flag_only_calibration_gas():
    x=np.zeros((3,9));x[0,0]=-5000;x[1,7]=-5000;x[2,8]=-1000
    y=analysis_view(x,{'dataset':'calibration'})
    assert y[0,0]==-5000 and np.isnan(y[1,7]) and y[2,8]==-1000 and x[1,7]==-5000

def test_other_dataset_unchanged():
    x=np.array([[-5000.],[1.]])
    np.testing.assert_array_equal(x,analysis_view(x,{'dataset':'beef'}))

def test_nonfinite():
    assert np.isnan(analysis_view(np.array([[np.inf]]),{'dataset':'fruit'})[0,0])

def test_correlations():
    c=correlation(np.array([[1,2,3,1],[2,4,2,1],[3,6,1,1]],float))
    np.testing.assert_allclose(c[:3,:3],[[1,1,-1],[1,1,-1],[-1,-1,1]])
    assert np.isnan(c[3,0])

def test_step_stats():
    d=step_stats(np.array([0,1,1,0,4],float));assert d['nonpositive_steps']==2 and d['positive_step_median']==2.5 and d['positive_step_max']==4

def test_describe():
    a=np.array([1.,2.,2.,3.]);d=describe(a,a);assert d['mean']==2 and d['repeated_pairs']==1 and d['valid_pairs']==3 and np.isclose(d['rms'],np.sqrt(4.5))

def test_mask_preserves_gap():
    d=describe(np.array([1.,-5000.,1.]),np.array([1.,np.nan,1.]));assert d['n_flagged']==1 and d['valid_pairs']==0 and d['mean']==1

def test_axis_units():
    a,l=axis_view(np.array([60,120]),{'dataset':'beef','axis_unit':'s'});np.testing.assert_array_equal(a,[1,2]);assert 'min' in l
    a,l=axis_view(np.array([2.6,2.8]),{'dataset':'staircase','axis_unit':'V'});assert '(V)' in l
