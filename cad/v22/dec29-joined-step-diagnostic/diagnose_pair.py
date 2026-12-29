"""Read-only native pair diagnostic, not a replacement acceptance gate.
Compare exact delivered and independently roundtripped STEP bytes, with hashes.
No geometry writing, healing, meshing or release-status changes.
"""
import argparse
from importlib.metadata import version
import hashlib
import json
import math
from pathlib import Path
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepCheck import BRepCheck_Analyzer, BRepCheck_NoError, BRepCheck_Shell
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_COMPOUND, TopAbs_COMPSOLID, TopAbs_SOLID, TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS, TopoDS_Iterator

EPS=(1e-6,1e-8,1e-10)

def digest(path):
 return hashlib.sha256(path.read_bytes()).hexdigest()

def leaves(shape):
 if shape.ShapeType() in (TopAbs_COMPOUND,TopAbs_COMPSOLID):
  it=TopoDS_Iterator(shape)
  while it.More():
   yield from leaves(it.Value());it.Next()
 else:yield shape

def read(path,expected_sha):
 actual=digest(path)
 if actual!=expected_sha.lower():raise ValueError(f'{path}: SHA256 mismatch')
 r=STEPControl_Reader()
 if r.ReadFile(str(path))!=IFSelect_RetDone:raise ValueError(f'{path}: STEP read failed')
 r.SetSystemLengthUnit(1.0)
 roots=r.NbRootsForTransfer()
 if not roots:raise ValueError(f'{path}: no transfer roots')
 for i in range(1,roots+1):
  if not r.TransferRoot(i):raise ValueError(f'{path}: transfer root {i} failed')
 shape=r.OneShape()
 ls=list(leaves(shape))
 if len(ls)!=1 or ls[0].ShapeType()!=TopAbs_SOLID or not BRepCheck_Analyzer(shape,True,False).IsValid():
  raise ValueError(f'{path}: expected exactly one valid solid and no extra geometry')
 solid=ls[0];shells=TopExp_Explorer(solid,TopAbs_SHELL);count=0
 while shells.More():
  count+=1
  if BRepCheck_Shell(TopoDS.Shell_s(shells.Current())).Closed()!=BRepCheck_NoError:raise ValueError(f'{path}: nonclosed shell')
  shells.Next()
 if not count:raise ValueError(f'{path}: no shells')
 return solid,dict(sha256=actual,roots=roots,shells=count)

def integrate(shape,eps=None):
 props=GProp_GProps()
 if eps is None:
  BRepGProp.VolumeProperties_s(shape,props,OnlyClosed=True,SkipShared=False,UseTriangulation=False);estimate=None
 else:
  estimate=BRepGProp.VolumeProperties_s(shape,props,Eps=eps,OnlyClosed=True,SkipShared=False)
 mass=props.Mass()
 if not math.isfinite(mass) or (estimate is not None and not math.isfinite(estimate)):raise ValueError('nonfinite integration result')
 return dict(volume_mm3=mass,relative_error_estimate=estimate)

def directed(a,b):
 op=BRepAlgoAPI_Cut(a,b)
 if not op.IsDone():raise ValueError('directed native material difference failed')
 result=op.Shape()
 solids=[x for x in leaves(result) if x.ShapeType()==TopAbs_SOLID]
 if not BRepCheck_Analyzer(result,True,False).IsValid():raise ValueError('invalid directed native material result')
 return sum(integrate(x,EPS[-1])['volume_mm3'] for x in solids)

def diagnose(original,original_sha,roundtrip,roundtrip_sha,signed_material=False):
 a,am=read(original,original_sha);b,bm=read(roundtrip,roundtrip_sha)
 out=dict(scope='diagnostic only; retain historical RED; no release decision',ocp_version=version('cadquery-ocp'),original=am,roundtrip=bm,integration=[])
 for eps in (None,*EPS):
  x,y=integrate(a,eps),integrate(b,eps)
  delta=abs(x['volume_mm3']-y['volume_mm3'])
  limit=max(.001,1e-6*abs(x['volume_mm3']))
  out['integration'].append(dict(method='existing nonadaptive/default overload' if eps is None else 'adaptive Gauss',eps=eps,original=x,roundtrip=y,absolute_delta_mm3=delta,unchanged_volume_limit_mm3=limit,volume_comparison_only_within_limit=delta<=limit))
 if signed_material:
  out['directed_material_diagnostic']=dict(original_missing_mm3=directed(a,b),roundtrip_added_mm3=directed(b,a),measurement_eps=EPS[-1])
 return out

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('original',type=Path);p.add_argument('roundtrip',type=Path)
 p.add_argument('--original-sha256',required=True);p.add_argument('--roundtrip-sha256',required=True)
 p.add_argument('--signed-material',action='store_true',help='Also execute two potentially expensive native differences, once on the exact pair.')
 x=p.parse_args()
 print(json.dumps(diagnose(x.original,x.original_sha256,x.roundtrip,x.roundtrip_sha256,x.signed_material),indent=2))

if __name__=='__main__':main()
