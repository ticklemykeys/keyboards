"""Explicit non-destructive comparator only; original default helper unchanged separately. Prospective/unexecuted.
Original default native volumes, no fuzzy/tolerance change. Explicit native
empty/contact classification. No signed material acceptance replacement.
"""
import math
from report_checked import report_checked
import cadquery as cq
from OCP.BOPAlgo import BOPAlgo_BOP,BOPAlgo_Operation
from OCP.TopTools import TopTools_ListOfShape
from OCP.TopAbs import (TopAbs_COMPOUND,TopAbs_COMPSOLID,TopAbs_SOLID,TopAbs_FACE,TopAbs_EDGE,TopAbs_VERTEX)
from OCP.TopoDS import TopoDS_Iterator
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRep import BRep_Tool
from OCP.Message import Message_Gravity
class Reject(RuntimeError):pass
def must(ok,msg):
    if not ok:raise Reject(msg)
def leaves(s):
    if s.ShapeType() in (TopAbs_COMPOUND,TopAbs_COMPSOLID):
        it=TopoDS_Iterator(s)
        while it.More():
            yield from leaves(it.Value());it.Next()
    else:yield s
def classify(q,*,single=False,allow_contact=False):
    must(q is not None and not q.wrapped.IsNull(),"null native shape")
    ll=list(leaves(q.wrapped));ss=[];cc=[]
    if ll:must(BRepCheck_Analyzer(q.wrapped,True).IsValid(),"invalid native aggregate")
    for t in ll:
        k=t.ShapeType()
        must(BRepCheck_Analyzer(t,True).IsValid(),"invalid native leaf")
        if k==TopAbs_SOLID:
            s=cq.Shape.cast(t);shell=s.Shells()
            must(bool(shell) and all(BRep_Tool.IsClosed_s(x.wrapped) for x in shell),"open or missing shell")
            z=s.Volume();must(math.isfinite(z)and z>0,"nonpositive or nonfinite native leaf mass")
            ss.append(s)
        elif k in (TopAbs_FACE,TopAbs_EDGE,TopAbs_VERTEX):cc.append(str(k))
        else:raise Reject("unsupported non-solid native leaf: "+str(k))
    if cc:must(allow_contact and not ss,"unexpected/mixed contact result")
    if single:must(len(ss)==1 and not cc,"expected one valid closed solid")
    return ss,cc
def mass(q,allow_contact=False):
    ss,cc=classify(q,allow_contact=allow_contact)
    v=math.fsum(s.Volume() for s in ss)
    must(math.isfinite(v)and v>=0,"invalid default native mass sum")
    return v
def empty():return cq.Compound.makeCompound([])
class Native:
    def __init__(self,report,save):self.ops=report;self.save=save
    def op(self,kind,a,b,label):
        info=dict(label=label,operation=kind,completed=False)
        self.ops.append(info);self.save()
        try:
            ss,cc=classify(a,allow_contact=True);ts,tc=classify(b,allow_contact=True)
            info["operand_material_counts"]=[len(ss),len(ts)];info["operand_contact_counts"]=[len(cc),len(tc)]
            if not ss or not ts:
                if kind=="common" or (kind=="cut" and not ss):q=empty()
                elif kind=="cut":q=a
                else:q=a if ss else b
                so,co=classify(q,allow_contact=True)
                info.update(completed=True,status="exact empty-material algebra",result_solids=len(so),result_contact_types=co)
                self.save();return q
            must(not cc and not tc,"mixed solid/contact operands")
            args=TopTools_ListOfShape();tools=TopTools_ListOfShape()
            args.Append(a.wrapped);tools.Append(b.wrapped)
            algo=BOPAlgo_BOP();algo.SetArguments(args);algo.SetTools(tools)
            algo.SetOperation({"common":BOPAlgo_Operation.BOPAlgo_COMMON,"cut":BOPAlgo_Operation.BOPAlgo_CUT,"fuse":BOPAlgo_Operation.BOPAlgo_FUSE}[kind]);algo.SetRunParallel(False)
            def validate(row):
                must(row["has_errors"] is False and row["has_warnings"] is False and row["failures"]==row["warning_count"]==row["alarms"]==0,"native errors/warnings/alarms")
            r=report_checked(algo,Message_Gravity,validate,info,self.save)
            q=cq.Shape.cast(r);so,co=classify(q,allow_contact=kind=="common")
            info.update(result_solids=len(so),result_contact_types=co,result_classification="solid" if so else ("contact-only" if co else "empty"),default_volume_mm3=mass(q,allow_contact=kind=="common"))
            self.save();return q
        except Exception as e:
            info["failure"]=f"{type(e).__name__}: {e}";self.save();raise
    def common(self,a,b,label):return self.op("common",a,b,label)
    def cut(self,a,b,label):return self.op("cut",a,b,label)
    def fuse(self,a,b,label):return self.op("fuse",a,b,label)
