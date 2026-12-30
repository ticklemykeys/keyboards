"""Synthetic-only partition membership diagnostic. No production verifier changes."""
import sys,time,json,os,math,itertools,hashlib
from pathlib import Path
if sys.flags.optimize:raise SystemExit('optimized Python refused')
import cadquery as cq
import OCP
from OCP.BOPAlgo import BOPAlgo_CellsBuilder,BOPAlgo_BOP,BOPAlgo_COMMON,BOPAlgo_CUT,BOPAlgo_FUSE
from OCP.BRep import BRep_Tool
from OCP.TopTools import TopTools_ListOfShape
from OCP.TopAbs import TopAbs_COMPOUND,TopAbs_COMPSOLID
from OCP.TopoDS import TopoDS_Iterator
from OCP.BRepTools import BRepTools
from OCP.TopTools import TopTools_FormatVersion
R=Path(__file__).resolve().parent
O=R/'proof';O.mkdir(exist_ok=False)
RESULT=O/'receipt.json'
V=cq.Vector
r={'status':'HOLD','scope':'synthetic research; independent application to production not validated; no threshold or branch changes','cadquery':cq.__version__,'OCP':OCP.__version__,'python':sys.version,'expected_runtime':{'cadquery':'2.7.0','OCP':'7.8.1.1'},'native_ops':[],'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'cases':[]}
def save():
 t=O/'receipt.tmp';t.write_text(json.dumps(r,indent=2,allow_nan=False)+'\n');os.replace(t,RESULT)
def leaves(s):
 if s.ShapeType()in(TopAbs_COMPOUND,TopAbs_COMPSOLID):
  i=TopoDS_Iterator(s)
  while i.More():yield from leaves(i.Value());i.Next()
 else:yield s
def all_solid(s,expected_count=None):
 if not s.isValid() or len(list(leaves(s.wrapped)))!=len(s.Solids()) or (expected_count is not None and len(s.Solids())!=expected_count) or any(len(x.Shells())!=1 or not BRep_Tool.IsClosed_s(x.Shells()[0].wrapped) or not math.isfinite(x.Volume()) or x.Volume()<=0 for x in s.Solids()):
  raise ValueError('invalid solids or non-solid leaf')
 return s
def vol(s):return math.fsum(x.Volume()for x in s.Solids())
def ls(items):
 ret=TopTools_ListOfShape()
 for s in items:ret.Append(s.wrapped)
 return ret
def filehash(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def partition(A,T,C,row):
 t=time.monotonic()
 args=[A,T,C];op=BOPAlgo_CellsBuilder();op.SetArguments(ls(args));op.SetNonDestructive(True);op.SetRunParallel(False);op.Perform()
 row['builder_errors']=op.HasErrors();row['builder_warnings']=op.HasWarnings();save()
 if op.HasErrors() or op.HasWarnings():raise ValueError('partition builder diagnostic')
 cells=all_solid(cq.Shape.cast(op.GetAllParts())).Solids()
 assigned=[];table={}
 for bits in itertools.product((0,1),repeat=3):
  if not any(bits):continue
  tag=''.join(map(str,bits));op.RemoveAllFromResult()
  op.AddToResult(ls([s for s,b in zip(args,bits)if b]),ls([s for s,b in zip(args,bits)if not b]),0,False)
  row.setdefault('cell_selection_status',{})[tag]={'warnings':op.HasWarnings(),'errors':op.HasErrors()};save()
  if op.HasErrors() or op.HasWarnings():raise ValueError('cell selection diagnostic')
  region=all_solid(cq.Shape.cast(op.Shape()))
  matched=[]
  for s in region.Solids():
   indices=[i for i,x in enumerate(cells)if s.wrapped.IsSame(x.wrapped)]
   if len(indices)!=1 or indices[0] in assigned:raise ValueError('cell missing identity or multiply classified')
   assigned+=indices;matched+=indices
  table[tag]={'volume_mm3':vol(region),'cell_indices':matched}
  row['membership']=table;save()
 if sorted(assigned)!=list(range(len(cells))):raise ValueError('unclassified partition cells')
 # For labels (stock, tool, candidate):
 # missing expected =100; extra = anything in C but not (A and not T):001,011,111.
 missing=table['100']['volume_mm3'];added=math.fsum(table[x]['volume_mm3']for x in ('001','011','111'))
 residuals=[]
 for i,s in enumerate(args):
  inferred=math.fsum(v['volume_mm3']for k,v in table.items()if k[i]=='1')
  residuals.append(abs(inferred-vol(s)))
 row.update(total_cells=len(cells),labelled_once=True,missing_mm3=missing,added_mm3=added,original_operand_scalar_residual_mm3=residuals,elapsed_s=time.monotonic()-t)
 save()
 if any(not math.isfinite(x) or x>=1e-4 for x in residuals):raise ValueError('unchanged scalar conservation limit')
 return missing,added
def bop(a,b,operation,label,expected_count=None):
 op=BOPAlgo_BOP();op.SetArguments(ls([a]));op.SetTools(ls([b]));op.SetOperation(operation);op.SetNonDestructive(True);op.SetRunParallel(False);op.Perform()
 status={'label':label,'errors':op.HasErrors(),'warnings':op.HasWarnings()}
 r['native_ops'].append(status);save()
 if status['errors'] or status['warnings']:raise ValueError(label+' native operation diagnostic')
 return all_solid(cq.Shape.cast(op.Shape()),expected_count)
def cm(a,b,label):return bop(a,b,BOPAlgo_COMMON,label)
def cut(a,b,label):return bop(a,b,BOPAlgo_CUT,label,1)
def fuse(a,b,label):return bop(a,b,BOPAlgo_FUSE,label,1)
def box(x,y,z,dx,dy,dz):return cq.Solid.makeBox(dx,dy,dz,V(x,y,z))
save()
try:
 if cq.__version__!='2.7.0' or OCP.__version__!='7.8.1.1':raise ValueError('unexpected native runtime')
 stock=box(0,0,0,20,16,8)
 tool=box(7,4,-1,4,5,10)
 marker=box(2,2,1,.2,.2,.3)
 candidate=cut(stock,tool,'exact candidate')
 cases=[
  ('exact-retained',candidate,(0,0),{}),
  ('omitted-material',cut(candidate,box(2,10,-1,1,1,10),'omitted material'),(8,0),{}),
  ('uncut-tool-material',stock,(0,160),{}),
  ('same-volume-shifted-cut',cut(stock,box(8,4,-1,4,5,10),'shifted cut'),(40,40),{}),
  ('near-coincident-2nm-shift',cut(stock,box(7+.000002,4,-1,4,5,10),'2nm shifted cut'),(.00008,.00008),{}),
  ('remote-equal-volume-edit',cut(cut(stock,box(7,4,-1,3,5,10),'partial tool'),box(2,9,-1,1,5,10),'remote edit'),(40,40),{}),
  ('protected-marker-cut',cut(candidate,box(1.9,1.9,0,.4,.4,2),'marker cut'),(.32,0),{}),
  ('outside-stock-outside-tool',fuse(candidate,box(19,1,1,2,1,1),'outside stock outside tool'),(0,1),{'001':1.,'011':0.,'111':0.}),
  ('outside-stock-inside-tool',fuse(candidate,box(7,5,-.5,.5,1,1),'outside stock inside tool'),(0,.5),{'001':0.,'011':.25,'111':.25}),
 ]
 for name,c,expected,classes in cases:
  row={'name':name,'expected_missing_added_mm3':expected,'expected_membership_controls_mm3':classes,'status':'HOLD','operands':{}}
  r['cases'].append(row);save()
  for k,s in zip(('stock','tool','candidate','marker'),(stock,tool,c,marker)):
   all_solid(s,1);p=O/f'{name}-{k}.brep'
   if not BRepTools.Write_s(s.wrapped,str(p),False,False,TopTools_FormatVersion.TopTools_FormatVersion_VERSION_1):raise ValueError('freeze failed')
   row['operands'][k]={'sha256':filehash(p),'volume_mm3':vol(s)};save()
  def fresh(k):
   p=O/f'{name}-{k}.brep'
   if filehash(p)!=row['operands'][k]['sha256']:raise ValueError('frozen artifact changed')
   return all_solid(cq.Shape.importBrep(str(p)),1)
  miss,add=partition(fresh('stock'),fresh('tool'),fresh('candidate'),row)
  row['marker_expected_mm3']=vol(fresh('marker'))
  row['marker_retained_mm3']=vol(cm(fresh('candidate'),fresh('marker'),name+' independent marker common'))
  row['marker_error_mm3']=abs(row['marker_expected_mm3']-row['marker_retained_mm3'])
  row['partition_material_gate_pass']=max(miss,add)<1e-5
  row['marker_gate_pass']=row['marker_error_mm3']<1e-7
  row['expected_volume_error_mm3']= [abs(miss-expected[0]),abs(add-expected[1])]
  row['expected_membership_error_mm3']={k:abs(row['membership'][k]['volume_mm3']-v)for k,v in classes.items()}
  row['input_scalar_delta_mm3']=abs(vol(fresh('stock'))-vol(fresh('candidate')))
  save()
  if max(row['expected_volume_error_mm3']+list(row['expected_membership_error_mm3'].values()))>=1e-5 or row['partition_material_gate_pass']!=(name=='exact-retained')or row['marker_gate_pass']!=(name!='protected-marker-cut'):raise ValueError(name+' expected negative-control mismatch')
  if any(filehash(O/f'{name}-{k}.brep')!=a['sha256']for k,a in row['operands'].items()):raise ValueError('frozen bytes changed')
  row['status']='SYNTHETIC_EXPECTED_RESULT';save()
 r['status']='SYNTHETIC_CONTROLS_PASS_NOT_PRODUCTION_PROOF'
except Exception as e:r['error']=str(e)or type(e).__name__
save();print(json.dumps(r,indent=2));raise SystemExit(int(r['status']=='HOLD'))
