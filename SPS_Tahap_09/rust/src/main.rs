mod convolution; mod spectral; mod filters; mod combination;
use std::io::{self,Read};
fn parse(s:&str)->Vec<f64>{s.split_whitespace().map(|x|x.parse::<f64>().expect("invalid number")).collect()}
fn main(){let op=std::env::args().nth(1).expect("operation");let mut s=String::new();io::stdin().read_to_string(&mut s).unwrap();let mut lines=s.lines();let x=parse(lines.next().expect("input"));let out=match op.as_str(){"conv"=>convolution::convolve(&x,&parse(lines.next().expect("kernel")),convolution::Mode::Valid).unwrap(),"fftmag"=>spectral::fft_radix2(&x.iter().map(|&re|spectral::C{re,im:0.}).collect::<Vec<_>>()).iter().map(|z|z.re.hypot(z.im)).collect(),_=>panic!("invalid operation")};for v in out{print!("{:.17e} ",v);}println!();}
