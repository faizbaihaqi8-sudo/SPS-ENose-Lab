import numpy as np
import pytest
from scipy import signal
from convolution import convolve, fir_causal, kernels, segments, score, apply

def test_manual():np.testing.assert_array_equal(convolve([1,2,3],[1,-1,2]),[1,1,3,1,6])
def test_identity():np.testing.assert_array_equal(convolve([2,-3,4],[1]),[2,-3,4])
def test_commutative():np.testing.assert_allclose(convolve([1,2,3],[4,5]),convolve([4,5],[1,2,3]))
def test_full_numpy():
    r=np.random.default_rng(12);x=r.normal(size=100);h=r.normal(size=9);np.testing.assert_allclose(convolve(x,h),np.convolve(x,h))
def test_same():np.testing.assert_array_equal(convolve([1,2,3],[1,-1,2],'same'),[1,3,1])
def test_valid():np.testing.assert_array_equal(convolve([1,2,3],[1,-1,2],'valid'),[3])
@pytest.mark.parametrize('x,h,mode',[([], [1],'full'),([1],[np.nan],'full'),([1],[1,2],'valid'),([1],[1],'bad')])
def test_invalid(x,h,mode):
    with pytest.raises(ValueError):convolve(x,h,mode)
def test_causal():
    x=np.arange(20.);h=kernels(5)['MA'];np.testing.assert_allclose(fir_causal(x,h),signal.lfilter(h,[1],x))
def test_fft():
    x=np.arange(20.);h=kernels(5)['Gaussian'];np.testing.assert_allclose(convolve(x,h),signal.fftconvolve(x,h),atol=1e-12)
@pytest.mark.parametrize('m',[5,9,21])
def test_dc_and_symmetry(m):
    for h in kernels(m).values():
        assert np.isclose(h.sum(),1);np.testing.assert_allclose(h,h[::-1],atol=1e-14);np.testing.assert_allclose(convolve(np.ones(50),h,'valid'),1)
def test_sg_scipy():np.testing.assert_allclose(kernels(9)['SG'],signal.savgol_coeffs(9,2),atol=1e-14)
def test_sg_quadratic():
    x=np.arange(25.)**2;np.testing.assert_allclose(convolve(x,kernels(5)['SG'],'valid'),x[2:-2],atol=1e-12)
def test_calibration_gap_and_sentinel():
    a=np.array([0,1,2,3,4,10,11,12,13,14,15]);x=np.arange(len(a),dtype=float);x[2]=-5000;assert segments(a,x,'calibration')[0]==[(0,2),(3,5),(5,11)];y,s,_,_=apply(x,a,'calibration',5);assert np.flatnonzero(np.isfinite(y[:,0])).tolist()==[7,8]
def test_fruit_gap():
    a=np.array([0,1,2,3,4,100,101,102,103,104]);x=np.arange(10.);y,s,lim,_=apply(x,a,'fruit',5);assert s==[(0,5),(5,10)] and lim==3;assert np.flatnonzero(np.isfinite(y[:,0])).tolist()==[2,7]
def test_no_window():
    y,s,_,_=apply(np.arange(4.),np.arange(4.),'fruit',5);assert score(np.arange(4.),y[:,0],s)['status']=='no_valid_window'
def test_constant_roughness():
    x=np.ones(9);y,s,_,_=apply(x,np.arange(9),'beef',5);r=score(x,y[:,0],s);assert r['status']=='undefined_roughness' and np.isclose(r['rms_change'],0)
def test_roughness_no_cross_segment():
    x=np.array([0,1,3,100,101,103.]);y=np.array([0,2,6,500,502,506.]);assert np.isclose(score(x,y,[(0,3),(3,6)])['roughness_ratio'],2)
