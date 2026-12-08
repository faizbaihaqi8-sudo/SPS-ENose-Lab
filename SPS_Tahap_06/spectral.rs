//! Reference implementation for Stage 6; standard library only. Not compiled in this environment.
use std::f64::consts::PI;
#[derive(Clone, Copy, Debug, Default)]
pub struct C { pub re: f64, pub im: f64 }
impl C {
    fn cis(a:f64)->Self { Self{re:a.cos(),im:a.sin()} }
    fn add(self,b:Self)->Self { Self{re:self.re+b.re,im:self.im+b.im} }
    fn sub(self,b:Self)->Self { Self{re:self.re-b.re,im:self.im-b.im} }
    fn mul(self,b:Self)->Self { Self{re:self.re*b.re-self.im*b.im,im:self.re*b.im+self.im*b.re} }
    fn conj(self)->Self { Self{re:self.re,im:-self.im} }
}
fn valid(x:&[C]) { assert!(!x.is_empty() && x.iter().all(|z|z.re.is_finite()&&z.im.is_finite())); }
pub fn dft(x:&[C])->Vec<C> {
    valid(x);let n=x.len();(0..n).map(|k|x.iter().enumerate().fold(C::default(),|a,(i,&v)|a.add(v.mul(C::cis(-2.0*PI*(k as f64)*(i as f64)/n as f64))))).collect()
}
pub fn fft_radix2(x:&[C])->Vec<C> {
    valid(x);let n=x.len();assert!(n.is_power_of_two());let mut a=x.to_vec();let mut j=0usize;
    for i in 1..n { let mut bit=n>>1;while j&bit!=0 {j^=bit;bit>>=1;}j^=bit;if i<j{a.swap(i,j);} }
    let mut m=2;while m<=n {for s in (0..n).step_by(m){for k in 0..m/2 {let u=a[s+k];let v=a[s+k+m/2].mul(C::cis(-2.0*PI*k as f64/m as f64));a[s+k]=u.add(v);a[s+k+m/2]=u.sub(v);}}if m==n{break;}m*=2;}
    a
}
pub fn ifft_radix2(x:&[C])->Vec<C>{let n=x.len() as f64;let a:Vec<_>=x.iter().map(|v|v.conj()).collect();fft_radix2(&a).iter().map(|v|C{re:v.re/n,im:-v.im/n}).collect()}
#[cfg(test)] mod tests {use super::*;#[test]fn four_point(){let x:Vec<_>=[1.,0.,-1.,0.].iter().map(|&re|C{re,im:0.}).collect();let a=fft_radix2(&x);let b=dft(&x);for (u,v) in a.iter().zip(b.iter()){assert!((u.re-v.re).abs()<1e-12&&(u.im-v.im).abs()<1e-12);}let z=ifft_radix2(&a);for(u,v)in z.iter().zip(x.iter()){assert!((u.re-v.re).abs()<1e-12&&u.im.abs()<1e-12);}}}
