import numpy as np
import pytest
from spectral import dft,idft,fft_radix2,ifft_radix2,goertzel,spectrum,longest_pair,axis_basis,psd,stft

def test_manual():np.testing.assert_allclose(dft([1,0,-1,0]),[0,2,0,2],atol=1e-12)
@pytest.mark.parametrize('n',[3,4,15,32])
def test_direct(n):
    x=np.random.default_rng(n).normal(size=n)+1j*np.arange(n);X=dft(x);np.testing.assert_allclose(X,np.fft.fft(x),atol=1e-10);np.testing.assert_allclose(idft(X),x,atol=1e-10);assert np.isclose(np.sum(abs(x)**2),np.sum(abs(X)**2)/n)
@pytest.mark.parametrize('n',[1,2,16,512,4096])
def test_radix(n):
    x=np.random.default_rng(n).normal(size=n);X=fft_radix2(x);np.testing.assert_allclose(X,np.fft.fft(x),atol=1e-10);np.testing.assert_allclose(ifft_radix2(X),x,atol=1e-10);assert np.isclose(np.sum(x*x),np.sum(abs(X)**2)/n)
@pytest.mark.parametrize('k',[0,1,7,15])
def test_goertzel(k):
    x=np.random.default_rng(2).normal(size=16);assert abs(goertzel(x,k)-np.fft.fft(x)[k])<1e-10
@pytest.mark.parametrize('n',[15,16])
def test_amplitude(n):
    t=np.arange(n);x=3+2*np.cos(2*np.pi*3*t/n);f,A=spectrum(x,1,'boxcar');assert np.isclose(A[0],3);assert np.isclose(A[3],2);assert np.isclose(f[3],3/n)
def test_odd_last_bin():
    n=15;_,A=spectrum(2*np.cos(2*np.pi*7*np.arange(n)/n),1,'boxcar');assert np.isclose(A[-1],2)
def test_nyquist():
    _,A=spectrum(3*(-1.)**np.arange(16),1,'boxcar');assert np.isclose(A[-1],3)
def test_padding():
    x=np.cos(2*np.pi*3*np.arange(32)/32);f,A=spectrum(x,32,'hann');g,B=spectrum(x,32,'hann',256);np.testing.assert_allclose(A,B[::8],atol=1e-12);assert np.isclose(g[1],.125)
def test_hann():
    _,A=spectrum(2*np.cos(2*np.pi*7*np.arange(64)/64),64,'hann');assert np.isclose(A[7],2)
def test_gap():assert longest_pair(np.ones(10),np.array([1,1,np.nan,1,1,1,1,1,1,1]),[(0,5),(5,10)])==(5,10)
def test_axes():
    assert axis_basis(dict(dataset='fruit',axis_unit='s',fs=None),np.arange(10)*67)==(1.,'cycles/sample');assert axis_basis(dict(dataset='staircase',axis_unit='V',fs=None),np.arange(10)*.2)==(5.,'cycles/V');assert axis_basis(dict(dataset='calibration',axis_unit='s',fs=None),np.arange(10))==(1.,'Hz')
def test_psd_stft():
    x=np.cos(2*np.pi*8*np.arange(256)/128);f,P=psd(x,128);assert f[P.argmax()]==8;f,t,Z=stft(x,128);assert Z.shape==(len(f),len(t));assert f[np.argmax(abs(Z).mean(axis=1))]==8
def test_invalid():
    with pytest.raises(ValueError):fft_radix2([1,2,3])
    with pytest.raises(ValueError):dft([np.nan])
    with pytest.raises(ValueError):spectrum([1,2],nfft=1)
