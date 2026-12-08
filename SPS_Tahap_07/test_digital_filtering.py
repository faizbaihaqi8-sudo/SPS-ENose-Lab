import numpy as np
import pytest
from scipy import signal
from digital_filtering import fir_design,butter_first,df2t,nonlinear,segments,apply,score

@pytest.mark.parametrize('kind,fc',[('lowpass',.1),('highpass',.1),('bandpass',(.08,.2)),('bandstop',(.08,.2))])
def test_fir_scipy(kind,fc):
    h=fir_design(41,fc,kind)
    np.testing.assert_allclose(h,signal.firwin(41,fc,fs=1.,pass_zero=kind,window='hamming'),atol=1e-14)
    np.testing.assert_allclose(h,h[::-1],atol=1e-14)
@pytest.mark.parametrize('kind',['lowpass','highpass'])
@pytest.mark.parametrize('fc',[.03,.05,.2])
def test_butter(kind,fc):
    b,a=butter_first(fc,kind);br,ar=signal.butter(1,fc,fs=1,btype=kind)
    np.testing.assert_allclose(b,br,atol=1e-15);np.testing.assert_allclose(a,ar,atol=1e-15)
    assert np.all(np.abs(np.roots(a))<1)
@pytest.mark.parametrize('order',[1,2,4])
def test_df2t(order):
    b,a=signal.butter(order,.1,fs=1.);x=np.random.default_rng(0).normal(size=100);zi=signal.lfilter_zi(b,a)*x[0]
    y,z=df2t(b,a,x,zi);r,rz=signal.lfilter(b,a,x,zi=zi)
    np.testing.assert_allclose(y,r,atol=1e-12);np.testing.assert_allclose(z,rz,atol=1e-12)
    y1,z1=df2t(b,a,x[:40],zi);y2,z2=df2t(b,a,x[40:],z1);np.testing.assert_allclose(np.r_[y1,y2],y)
def test_hampel_impulse():
    x=np.ones(11);x[5]=100;m,h,f=nonlinear(x,5)
    np.testing.assert_equal(m,np.ones(7));np.testing.assert_equal(h,np.ones(7));assert f.sum()==1
def test_hampel_constant():
    m,h,f=nonlinear(np.ones(10),5);assert not f.any();np.testing.assert_equal(h,np.ones(6))
def test_segments_calibration():
    x=np.ones(8);x[2]=-5000;a=np.array([0,1,2,3,4,4,5,6]);assert segments(a,x,'calibration')==[(0,2),(3,5),(5,8)]
def test_segments_fruit():
    assert segments([0,1,2,100,101,102],np.ones(6),'fruit')==[(0,3),(3,6)]
def test_no_cross_gap():
    x=np.r_[np.ones(16),np.ones(16)*100];a=np.r_[np.arange(16),np.arange(100,116)];y,_,_=apply(x,a,'fruit');assert np.isnan(y[14:18,0]).all();np.testing.assert_allclose(y[:16,1],1);np.testing.assert_allclose(y[16:,1],100)
def test_sentinel_not_imputed():
    x=np.ones(40);x[20]=-5000;y,flags,segs=apply(x,np.arange(40),'calibration');assert np.isnan(y[20]).all() and not flags[20];np.testing.assert_allclose(y[np.isfinite(y)],1,atol=1e-12)
def test_short_zero_phase():
    y,_,_=apply(np.ones(5),np.arange(5),'fruit');assert np.isnan(y[:,2]).all() and np.isfinite(y[:,1]).all()
def test_zero_phase_impulse():
    x=np.zeros(301);x[150]=1;y,_,_=apply(x,np.arange(301),'mixed_explosives');assert np.argmax(y[:,2])==150;assert np.argmax(y[:,1])>150
    np.testing.assert_allclose(y[50:251,2],y[50:251,2][::-1],atol=1e-7)
def test_roughness_constant():
    x=np.ones(10);n,r,rr=score(x,x,[(0,10)],np.ones(10,bool));assert n==10 and r==0 and np.isnan(rr)
def test_bad_fir():
    with pytest.raises(ValueError):fir_design(4,.1)
    with pytest.raises(ValueError):fir_design(5,.6)
def test_bad_nonlinear():
    with pytest.raises(ValueError):nonlinear(np.ones(3),5)
