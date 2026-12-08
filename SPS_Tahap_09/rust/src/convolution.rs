// Stage 5 core: standalone Rust, no external crates. Test: rustc --test convolution.rs -o conv_test
#[derive(Clone,Copy)] pub enum Mode { Full, Same, Valid }
pub fn convolve(x: &[f64], h: &[f64], mode: Mode) -> Result<Vec<f64>, &'static str> {
    if x.is_empty() || h.is_empty() || !x.iter().chain(h).all(|v|v.is_finite()) {return Err("invalid input");}
    let (n,m)=(x.len(),h.len()); let mut y=vec![0.;n+m-1];
    for (k,&hk) in h.iter().enumerate(){for (i,&xi) in x.iter().enumerate(){y[k+i]+=hk*xi;}}
    match mode {Mode::Full=>Ok(y),Mode::Same=>{let s=(m-1)/2;Ok(y[s..s+n].to_vec())},Mode::Valid=>{if n<m {Err("N < M")}else{Ok(y[m-1..n].to_vec())}}}
}
pub fn fir_causal(x:&[f64],h:&[f64])->Result<Vec<f64>,&'static str>{
    if x.is_empty() || h.is_empty() || !x.iter().chain(h).all(|v|v.is_finite()){return Err("invalid input");}
    let mut state=vec![0.;h.len()];let mut y=Vec::with_capacity(x.len());
    for &v in x {state.rotate_right(1);state[0]=v;y.push(state.iter().zip(h).map(|(a,b)|a*b).sum());}Ok(y)
}
#[cfg(test)] mod tests {use super::*;
#[test] fn manual(){assert_eq!(convolve(&[1.,2.,3.],&[1.,-1.,2.],Mode::Full).unwrap(),vec![1.,1.,3.,1.,6.]);}
#[test] fn modes(){assert_eq!(convolve(&[1.,2.,3.],&[1.,-1.,2.],Mode::Same).unwrap(),vec![1.,3.,1.]);assert_eq!(convolve(&[1.,2.,3.],&[1.,-1.,2.],Mode::Valid).unwrap(),vec![3.]);}
#[test] fn streaming(){assert_eq!(fir_causal(&[1.,2.,3.],&[1.,-1.,2.]).unwrap(),vec![1.,1.,3.]);}
#[test] fn identity(){assert_eq!(convolve(&[2.,-3.,4.],&[1.],Mode::Full).unwrap(),vec![2.,-3.,4.]);}
#[test] fn invalid(){assert!(convolve(&[1.],&[1.,2.],Mode::Valid).is_err());}
}
