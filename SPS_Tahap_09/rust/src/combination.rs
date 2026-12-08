// Reference implementation for slide 149. Run: rustc --test signal_combination.rs -o test_signal && ./test_signal
pub fn pointwise(x: &[f64], z: &[f64]) -> Result<(Vec<f64>, Vec<f64>, Vec<f64>), &'static str> {
    if x.is_empty() || x.len() != z.len() || !x.iter().chain(z.iter()).all(|v| v.is_finite()) {
        return Err("Inputs must be equal-length finite nonempty vectors");
    }
    let mut sum = Vec::with_capacity(x.len());
    let mut diff = Vec::with_capacity(x.len());
    let mut prod = Vec::with_capacity(x.len());
    for (&a, &b) in x.iter().zip(z.iter()) { sum.push(a+b); diff.push(a-b); prod.push(a*b); }
    Ok((sum, diff, prod))
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn manual() { let (a,b,c)=pointwise(&[1.,2.,3.], &[3.,1.,-1.]).unwrap(); assert_eq!(a,vec![4.,3.,2.]); assert_eq!(b,vec![-2.,1.,4.]); assert_eq!(c,vec![3.,2.,-3.]); }
    #[test] fn invalid_length(){assert!(pointwise(&[1.],&[1.,2.]).is_err());}
    #[test] fn invalid_finite(){assert!(pointwise(&[f64::NAN],&[1.]).is_err());}
    #[test] fn invalid_empty(){assert!(pointwise(&[],&[]).is_err());}
    #[test] fn mixing(){let t:Vec<f64>=(0..1000).map(|i|i as f64/1000.).collect();let x:Vec<f64>=t.iter().map(|t|(2.*std::f64::consts::PI*35.*t).cos()).collect();let z:Vec<f64>=t.iter().map(|t|(2.*std::f64::consts::PI*110.*t).cos()).collect();let (_,_,p)=pointwise(&x,&z).unwrap();for (&y,&t) in p.iter().zip(t.iter()){let r=0.5*((2.*std::f64::consts::PI*75.*t).cos()+(2.*std::f64::consts::PI*145.*t).cos());assert!((y-r).abs()<1e-10);}}
}
