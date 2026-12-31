use std::{env,fs::File,io::{BufReader,Read},path::Path};
const MAX_FACES:usize=3_000_000; const DIR:u32=1<<31;
#[derive(Clone,Copy,Eq,PartialEq,Ord,PartialOrd)] struct Vert([u32;3],u32);
#[derive(Clone,Copy,Eq,PartialEq,Ord,PartialOrd)] struct Edge(u32,u32,u32,u32);
struct Dsu(Vec<i32>);
impl Dsu{
 fn new(n:usize)->Result<Self,String>{Ok(Self(filled(n,-1i32)?))}
 fn find(&mut self,a:u32)->u32{let mut r=a;while self.0[r as usize]>=0{r=self.0[r as usize] as u32;}let mut i=a;while i!=r{let p=self.0[i as usize] as u32;self.0[i as usize]=r as i32;i=p;}r}
 fn join(&mut self,a:u32,b:u32){let(mut a,mut b)=(self.find(a),self.find(b));if a==b{return}if self.0[a as usize]>self.0[b as usize]{std::mem::swap(&mut a,&mut b)}self.0[a as usize]+=self.0[b as usize];self.0[b as usize]=a as i32;}
}
fn reserved<T>(n:usize)->Result<Vec<T>,String>{let mut v=Vec::new();v.try_reserve_exact(n).map_err(|_|"allocation refused".to_owned())?;Ok(v)}
fn filled<T:Clone>(n:usize,x:T)->Result<Vec<T>,String>{let mut v=reserved(n)?;v.resize(n,x);Ok(v)}
fn sub(a:[f64;3],b:[f64;3])->[f64;3]{std::array::from_fn(|i|a[i]-b[i])}
fn cross(a:[f64;3],b:[f64;3])->[f64;3]{[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]}
fn dot(a:[f64;3],b:[f64;3])->f64{a[0]*b[0]+a[1]*b[1]+a[2]*b[2]}
fn kahan(sum:&mut f64,err:&mut f64,x:f64){let y=x-*err;let t=*sum+y;*err=(t-*sum)-y;*sum=t;}
fn audit(path:&Path,expected:usize)->Result<bool,String>{
 let f=File::open(path).map_err(|e|e.to_string())?;let meta=f.metadata().map_err(|e|e.to_string())?;
 if !meta.is_file()||meta.len()<84||meta.len()>84+50*MAX_FACES as u64{return Err("refused regular binary STL size bound".into())}
 let mut r=BufReader::new(f);let mut head=[0u8;84];r.read_exact(&mut head).map_err(|e|e.to_string())?;
 let n=u32::from_le_bytes(head[80..84].try_into().unwrap()) as usize;
 if n==0||n>MAX_FACES||expected==0||expected>n||meta.len()!=84+50*n as u64{return Err("refused face count/length/components".into())}
 let nc=n*3;let mut verts=reserved::<Vert>(nc)?;let mut face_vol=reserved::<f64>(n)?;let mut deg=0usize;
 let mut rec=[0u8;50];for face in 0..n{r.read_exact(&mut rec).map_err(|e|e.to_string())?;let mut p=[[0f64;3];3];let mut keys=[[0u32;3];3];
  for i in 0..12{let u=u32::from_le_bytes(rec[4*i..4*i+4].try_into().unwrap());let x=f32::from_bits(u);if !x.is_finite(){return Err(format!("nonfinite normal/coordinate at face {face}"))}if i>=3{let j=(i-3)/3;let k=(i-3)%3;p[j][k]=x as f64;keys[j][k]=if x==0.0{0}else{u};}}
  let a=cross(sub(p[1],p[0]),sub(p[2],p[0]));if a==[0.0;3]{deg+=1;}
  face_vol.push(dot(p[0],cross(p[1],p[2]))/6.0);for j in 0..3{verts.push(Vert(keys[j],(face*3+j)as u32));}
 }
 let mut extra=[0u8;1];if r.read(&mut extra).map_err(|e|e.to_string())?!=0{return Err("trailing bytes".into())}
 verts.sort_unstable();let mut vids=filled(nc,0u32)?;let mut nv=0usize;let mut prev=None;for Vert(key,c) in verts{if prev!=Some(key){nv+=1;prev=Some(key)}vids[c as usize]=(nv-1)as u32;}
 let mut faces=reserved::<[u32;3]>(n)?;let mut repeated=0usize;for v in vids.chunks_exact(3){let mut a=[v[0],v[1],v[2]];a.sort_unstable();if a[0]==a[1]||a[1]==a[2]{repeated+=1}faces.push(a)}faces.sort_unstable();let duplicate=faces.windows(2).filter(|a|a[0]==a[1]).count();drop(faces);
 let mut edges=reserved::<Edge>(nc)?;for f in 0..n{for j in 0..3{let c=(3*f+j)as u32;let d=(3*f+(j+1)%3)as u32;let a=vids[c as usize];let b=vids[d as usize];if a<b{edges.push(Edge(a,b,c|DIR,d))}else{edges.push(Edge(b,a,d,c))}}}edges.sort_unstable();
 let(mut boundary,mut nonmanifold,mut wind)=(0usize,0usize,0usize);let mut fd=Dsu::new(n)?;let mut cd=Dsu::new(nc)?;let mut i=0;
 while i<edges.len(){let mut j=i+1;while j<edges.len()&&(edges[j].0,edges[j].1)==(edges[i].0,edges[i].1){j+=1}match j-i{1=>boundary+=1,2=>{let Edge(_,_,a,b)=edges[i];let Edge(_,_,c,d)=edges[i+1];if ((a^c)&DIR)==0{wind+=1}let (a,c)=(a&!DIR,c&!DIR);fd.join(a/3,c/3);cd.join(a,c);cd.join(b,d);},_=>nonmanifold+=1}i=j;}drop(edges);
 let mut roots=filled(nv,u32::MAX)?;let mut bad=filled(nv,false)?;for (c,&v) in vids.iter().enumerate(){let rr=cd.find(c as u32);let v=v as usize;if roots[v]==u32::MAX{roots[v]=rr}else if roots[v]!=rr{bad[v]=true}}let bad_links=bad.into_iter().filter(|x|*x).count();drop(roots);drop(cd);drop(vids);
 let mut volumes=filled(n,(0f64,0f64))?;let mut total=0.;let mut err=0.;for (i,v) in face_vol.into_iter().enumerate(){let rr=fd.find(i as u32)as usize;let (s,e)=&mut volumes[rr];kahan(s,e,v);kahan(&mut total,&mut err,v);}
 let mut components=0usize;let mut bad_volume=0usize;for i in 0..n{if fd.find(i as u32)==i as u32{components+=1;if !volumes[i].0.is_finite()||volumes[i].0<=0.{bad_volume+=1}}}
 let pass=deg==0&&repeated==0&&duplicate==0&&boundary==0&&nonmanifold==0&&wind==0&&bad_links==0&&components==expected&&bad_volume==0&&total.is_finite()&&total>0.;
 println!("{{\"experimental\":true,\"faces\":{},\"vertices\":{},\"degenerate\":{},\"repeated_vertex_faces\":{},\"duplicate\":{},\"boundary\":{},\"nonmanifold\":{},\"winding_conflicts\":{},\"nonmanifold_vertex_links\":{},\"components\":{},\"expected_components\":{},\"nonpositive_components\":{},\"signed_volume_mm3\":{},\"pass\":{}}}",n,nv,deg,repeated,duplicate,boundary,nonmanifold,wind,bad_links,components,expected,bad_volume,total,pass);Ok(pass)
}
fn main(){let a:Vec<_>=env::args_os().collect();if a.len()<2||a.len()>3{eprintln!("usage: scalable_raw_stl PATH [expected-components]");std::process::exit(2)}let expected=if a.len()==3{a[2].to_str().and_then(|s|s.parse::<usize>().ok()).unwrap_or(0)}else{1};match audit(Path::new(&a[1]),expected){Ok(true)=>{},Ok(false)=>std::process::exit(1),Err(e)=>{eprintln!("HOLD: {e}");std::process::exit(2)}}}
