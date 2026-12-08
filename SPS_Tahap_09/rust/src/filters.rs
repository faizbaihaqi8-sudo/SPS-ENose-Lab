//! Draft Rust core (not compiled in this environment). Normalized cutoff cycles/sample.
pub fn butter_first(fc:f64, highpass:bool)->([f64;2],[f64;2]) {
    assert!(fc>0.0 && fc<0.5);
    let c=(std::f64::consts::PI*fc).tan();
    let b=if highpass {[1.0/(1.0+c),-1.0/(1.0+c)]} else {[c/(1.0+c);2]};
    (b,[1.0,(c-1.0)/(c+1.0)])
}
pub fn df2t(b:&[f64],a:&[f64],x:&[f64],state:&mut[f64])->Vec<f64>{
    assert!(!a.is_empty() && !b.is_empty() && a[0]!=0.0);
    let n=a.len().max(b.len())-1;assert_eq!(state.len(),n);
    let mut out=Vec::with_capacity(x.len());
    for &v in x {let y=b[0]/a[0]*v+state.first().copied().unwrap_or(0.0);out.push(y);
        for i in 0..n {let next=state.get(i+1).copied().unwrap_or(0.0);state[i]=next+b.get(i+1).copied().unwrap_or(0.0)/a[0]*v-a.get(i+1).copied().unwrap_or(0.0)/a[0]*y;}}
    out
}
fn median(mut x:Vec<f64>)->f64{x.sort_by(|a,b|a.total_cmp(b));x[x.len()/2]}
pub fn hampel_valid(x:&[f64],m:usize,nsigma:f64)->Vec<f64>{
    assert!(m>=3 && m%2==1 && x.len()>=m && x.iter().all(|v|v.is_finite()));
    x.windows(m).map(|w|{let med=median(w.to_vec());let mad=median(w.iter().map(|v|(v-med).abs()).collect());let c=w[m/2];if (c-med).abs()>nsigma*1.4826*mad {med} else {c}}).collect()
}
#[cfg(test)] mod tests {use super::*;#[test] fn impulse(){assert_eq!(hampel_valid(&[1.,1.,100.,1.,1.],5,3.),vec![1.]);} #[test] fn dc(){let (b,a)=butter_first(0.05,false);assert!(((b[0]+b[1])/(a[0]+a[1])-1.).abs()<1e-12);}}
