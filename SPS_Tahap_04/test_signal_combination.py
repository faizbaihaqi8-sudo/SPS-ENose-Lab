import numpy as np
import pytest
from signal_combination import pointwise,zscore,select_pair,compute

def test_manual():
    a,b,c=pointwise([1,2,3],[3,1,-1]);assert a.tolist()==[4,3,2];assert b.tolist()==[-2,1,4];assert c.tolist()==[3,2,-3]
@pytest.mark.parametrize('a,b',[([1],[1,2]),([np.nan],[1]),([],[]),([[1]],[[1]])])
def test_invalid(a,b):
    with pytest.raises(ValueError):pointwise(a,b)
def test_zscore():
    x=zscore([2,4,6,8]);assert abs(x.mean())<1e-12;assert np.isclose(x.var(ddof=1),1)
def test_constant():
    _,s=compute([1,1,1],[1,2,3],[True]*3);assert s['status']=='constant_channel'
def test_insufficient():
    _,s=compute([1,2,3],[1,2,3],[True,False,True]);assert s['status']=='insufficient_pairs'
@pytest.mark.parametrize('v',[[1,2,3,4],[4,3,2,1],[1,4,2,3]])
def test_variance(v):
    _,s=compute([1,2,3,4],v,[True]*4);assert s['identity_error']<1e-12
def test_mask():
    c,s=compute([1,2,3,999],[2,3,4,888],[True,True,True,False]);assert np.isnan(c[-1]).all();assert s['n_valid']==3

def test_fruit_gap():
    a,u,v,mask,_,_,mode,th=select_pair(np.arange(5.)[:,None],np.array([0,1,2,100,101]),{'dataset':'fruit','channels':['mq135']});assert mask.tolist()==[True,True,False,True];assert mode=='lag_pair';assert th==3

def test_calibration_mask():
    x=np.ones((4,46));x[1,7]=-5000;_,_,_,mask,*_=select_pair(x,np.arange(4),{'dataset':'calibration','channels':[str(i) for i in range(46)]});assert mask.tolist()==[True,False,True,True]
