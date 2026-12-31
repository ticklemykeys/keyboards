"""Merge existing DFM advisory receipts; no geometry, slicing or release authority."""
import argparse, hashlib, json, math, re
from pathlib import Path

SCHEMA="tmk-dfm-lint-bundle/1"
OUT="tmk-dfm-lint-report/1"
SLICED="140190a8065a5bceb3256df1a4e22257d91fc2a8"
SOLID="b89b58f29f5ac1a0305e2f81d6d71b1d3dcd2d81"
ARCHIVE="e70da560a86f6598ee361e1165636622b857c5cb"
PRODUCERS={"sliced":SLICED,"required_solid":SOLID,"archive_region":ARCHIVE}
DIGEST_KEYS=("source_commit","model_sha256","sliced_model_sha256","pose_sha256",
             "profile_sha256","gcode_sha256")
MAX_INPUT=32*1024*1024
MAX_RECEIPTS=2000
ID=re.compile(r"[A-Za-z0-9_.:/-]{1,160}\Z")
SHA=re.compile(r"[0-9a-f]{64}\Z")
COMMIT=re.compile(r"[0-9a-f]{40}\Z")

class Unknown(ValueError): pass
def demand(ok,msg):
    if not ok:raise Unknown(msg)
def obj(x,msg):demand(type(x)is dict,msg);return x
def arr(x,msg):demand(type(x)is list,msg);return x
def exact(x,required,optional=()):
    obj(x,"object required");k=set(x)
    demand(set(required)<=k and k<=set(required)|set(optional),"unexpected/missing fields: "+str(sorted(k^set(required))))
def ident(s):demand(isinstance(s,str) and ID.fullmatch(s),"invalid ID");return s
def digest(s,commit=False):demand(isinstance(s,str) and (COMMIT if commit else SHA).fullmatch(s),"invalid digest");return s
def num(x,lo=0,hi=10**9):
    demand(type(x)in (int,float) and math.isfinite(x) and lo<=x<=hi,"invalid finite number")
    return x
def count(x,lo=0,hi=10**9):demand(type(x)is int and lo<=x<=hi,"invalid count");return x
def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def report_hash(o):return hashlib.sha256(canonical(o)).hexdigest()

def validate_identity(ctx):
    exact(ctx,DIGEST_KEYS)
    for k in DIGEST_KEYS:digest(ctx[k],k=="source_commit")
    return ctx

def validate_policy(p):
    exact(p,("mode","identity","owner_profile","wall_loop_scope_sha256","wall_loop_min_checked",
             "unsupported_partial_length_mm","required_regions"))
    demand(p["mode"] in ("owner_profile","synthetic_control"),"unexpected mode")
    validate_identity(p["identity"])
    op=p["owner_profile"]
    exact(op,("id","export_sha256","effective_settings_sha256","basis"))
    ident(op["id"]);digest(op["export_sha256"]);digest(op["effective_settings_sha256"])
    demand(op["basis"]==("owner_export" if p["mode"]=="owner_profile" else "synthetic_control"),
           "profile evidence basis/mode mismatch")
    demand(op["effective_settings_sha256"]==p["identity"]["profile_sha256"],"policy profile mismatch")
    digest(p["wall_loop_scope_sha256"])
    count(p["wall_loop_min_checked"],1)
    num(p["unsupported_partial_length_mm"])
    regions=arr(p["required_regions"],"required regions list")
    ids=set();wanted={}
    demand(len(regions)<=MAX_RECEIPTS,"too many regions")
    for r in regions:
        exact(r,("id","spec_sha256","intent","layer_z_mm"))
        i=ident(r["id"]);demand(i not in ids,"duplicate region ID");ids.add(i)
        digest(r["spec_sha256"])
        demand(r["intent"]=="required_solid","unsupported region intent; optional geometry never becomes required")
        zlist=arr(r["layer_z_mm"],"region layer list")
        demand(zlist,"required region needs declared layers")
        for z in zlist:
            num(z,0,10000)
            k=(i,z)
            demand(k not in wanted,"duplicate region layer")
            wanted[k]=r["spec_sha256"]
    demand(len(wanted)<=MAX_RECEIPTS,"too many region layer receipts")
    return wanted

def envelope(r,policy):
    exact(r,("kind","producer_commit","basis","identity","scope_complete","scope_sha256","report_sha256","report"),("region_id","region_spec_sha256"))
    k=r["kind"];demand(k in PRODUCERS and r["producer_commit"]==PRODUCERS[k],"unknown producer revision")
    expected="actual_toolpaths" if policy["mode"]=="owner_profile" else "synthetic_controls"
    demand(r["basis"]==("native_geometry" if k=="archive_region" else expected),"receipt evidence basis/mode mismatch")
    validate_identity(r["identity"])
    demand(r["identity"]==policy["identity"],"receipt identity mismatch")
    demand(type(r["scope_complete"])is bool,"scope completeness must be explicit")
    digest(r["scope_sha256"]);digest(r["report_sha256"])
    report=obj(r["report"],"report object required")
    demand(report_hash(report)==r["report_sha256"],"report canonical digest mismatch")
    if k=="required_solid":
        ident(r.get("region_id"));digest(r.get("region_spec_sha256"))
    else:demand("region_id" not in r and "region_spec_sha256" not in r,"unexpected region binding")
    return k,report

def sliced_receipt(r,d,p):
    # Read original producer fields; envelope alone never clears a warning.
    demand(d.get("release_authority") is False,"sliced receipt cannot grant release")
    demand(d.get("input_gcode_sha256")==p["identity"]["gcode_sha256"],"G-code digest mismatch")
    demand(d.get("effective_settings_sha256")==p["identity"]["profile_sha256"],"effective settings digest mismatch")
    demand(d.get("profile_id_operator_assertion")==p["owner_profile"]["id"],"profile ID mismatch")
    demand(d.get("regions_sha256")==p["wall_loop_scope_sha256"] and r["scope_sha256"]==p["wall_loop_scope_sha256"],"wall scope digest mismatch")
    ev=obj(d.get("slicer_evidence"),"missing slicer warning evidence")
    # Missing companion metadata stays unknown, but must not suppress
    # an independently matched positive warning from the other channel.
    e=ev.get("embedded") if isinstance(ev.get("embedded"),dict) else {}
    c=ev.get("external_cli") if isinstance(ev.get("external_cli"),dict) else {}
    warnings=[]
    # Any declared warning status or details override no-warning flags;
    # unknown schema/list types cannot become absence of warnings.
    si=e.get("slice_info") if isinstance(e.get("slice_info"),dict) else {}
    stat=e.get("statistics") if isinstance(e.get("statistics"),dict) else {}
    settings=e.get("embedded_settings") if isinstance(e.get("embedded_settings"),dict) else {}
    embedded_w=si.get("warnings")
    cli_w=c.get("warnings");plate_w=c.get("plate_warning_messages")
    diff=settings.get("different_keys")
    if ev.get("status")=="HOLD" or e.get("status")=="REPORTED_WARNINGS" or c.get("status")=="REPORTED_ERROR_OR_WARNING":
        warnings.append("producer reports HOLD or warning/error")
    if any(isinstance(x,list) and x for x in (embedded_w,cli_w,plate_w)):warnings.append("explicit embedded/CLI warning list")
    if type(c.get("return_code")) is int and c["return_code"]!=0:warnings.append("nonzero slice return code")
    if isinstance(diff,list) and any(isinstance(k,str) and k!="version" for k in diff):warnings.append("embedded/effective settings differ")
    if warnings:return "HOLD",warnings
    hashes=(e.get("embedded_project_settings_sha256"),si.get("sha256"),stat.get("sha256"),c.get("sha256"))
    complete=(r["scope_complete"] and all(isinstance(h,str) and SHA.fullmatch(h) for h in hashes)
              and si.get("status")=="NO_WARNINGS_REPORTED"
              and settings.get("external_value_comparison")=="EQUAL_VALUES"
              and "different_keys" in settings
              and (p["mode"]=="synthetic_control" or d.get("metadata_policy")=="orca-2.5.5-stateful")
              and ev.get("status")=="NO_WARNINGS_REPORTED_NOT_QUALIFIED" and
              e.get("status")==c.get("status")=="NO_WARNINGS_REPORTED" and
              isinstance(embedded_w,list) and isinstance(cli_w,list) and isinstance(plate_w,list) and
              isinstance(diff,list) and not diff and c.get("strict_mode_reported") is True and
              type(c.get("return_code"))is int and c["return_code"]==0 and
              obj(stat,"missing statistics").get("status")=="DIAGNOSTIC" and settings.get("status")=="DIAGNOSTIC")
    # Risk survives PARTIAL_UNKNOWN, but path completeness must still be shown
    # for a no-detected-issue outcome.
    if d.get("status")!="DIAGNOSTIC_ONLY":return "UNKNOWN",["incomplete/unavailable parsed path evidence"]
    rings=obj(d.get("ordered_rings"),"missing ordered wall-loop evidence")
    checks=count(rings.get("wall_loop_candidates_checked"))
    risks=arr(rings.get("risk_candidates"),"missing wall risk candidates")
    threshold=p["unsupported_partial_length_mm"]
    findings=[]
    for risk in risks:
        n=num(risk.get("length_without_prior_or_earlier_same_layer_overlap_mm"))
        whole=risk.get("whole_loop_without_prior_or_earlier_overlap")
        demand(type(whole)is bool,"unknown whole-loop evidence")
        total=num(risk.get("total_centerline_length_mm"))
        demand(n>0 and n<=total+1e-6 and (not whole or abs(n-total)<=1e-6),"inconsistent ordered risk length")
        lines=arr(risk.get("line_range"),"missing wall risk line range")
        demand(len(lines)==2 and count(lines[0],1)<=count(lines[1],1),"invalid wall risk line range")
        if whole or n>threshold:findings.append({"z_mm":num(risk.get("z_mm"),0,10000),
            "line_range":lines,"unsupported_centerline_mm":n,"whole_loop":whole})
    if findings:return "REVIEW",findings
    if (not complete or rings.get("status")!="DIAGNOSTIC" or checks<p["wall_loop_min_checked"] or
        rings.get("unknown_nonadjacent_layers")!=[] or rings.get("unknown_wall_runs")!=[]):
        return "UNKNOWN",["warning channels, wall coverage or path scope incomplete"]
    return "CLEAR",["no scoped ordered-wall candidate exceeded declared threshold; not adequate-support proof"]

def solid_receipt(r,d,p,wanted):
    demand(d.get("schema")=="tmk-required-solid-report/1" and d.get("manufacturing_release") is False,
           "unexpected required solid report")
    if d.get("status")=="UNKNOWN":return None,"UNKNOWN",["producer reports UNKNOWN"]
    for rk,pk in (("model_sha256","model_sha256"),("gcode_sha256","gcode_sha256"),("pose_sha256","pose_sha256"),("profile_sha256","profile_sha256")):
        demand(d.get(rk)==p["identity"][pk],"required-solid "+rk+" mismatch")
    demand(d.get("frame")=="print-bed-mm","required-solid frame mismatch")
    z=num(d.get("z_mm"),0,10000);key=(r["region_id"],z)
    demand(key in wanted,"unexpected required region/layer")
    demand(r["region_spec_sha256"]==wanted[key] and r["scope_sha256"]==wanted[key],"region spec digest mismatch")
    robust=num(d.get("robust_uncovered_mm2"))
    floor=num(d.get("numeric_component_reporting_floor_mm2"),0,1e-10)
    demand(floor==1e-10,"unexpected required-solid reporting floor")
    demand(num(d.get("required_core_area_mm2"))>0 and num(d.get("required_area_mm2"))>0,"empty required ROI")
    status=d.get("status")
    trs=arr(d.get("transects"),"missing transects")
    if status=="ADVISORY_REVIEW" or robust>floor or any(t.get("status")=="ADVISORY_REVIEW" for t in trs):
        return key,"REVIEW",[{"robust_uncovered_mm2":robust,"components":d.get("robust_components",[])}]
    # Uncertainties include nominal/possible gaps. Do not silently treat as
    # clear just because the tolerance-robust lower bound is zero.
    if (r["scope_complete"] and status=="ADVISORY_NO_DETECTED_OMISSION" and
        num(d.get("nominal_uncovered_mm2"))<=floor and num(d.get("possible_uncovered_mm2"))<=floor and
        all(t.get("status")=="ADVISORY_COUNT_MET" for t in trs) and
        d.get("component_report_truncated") is False):
        return key,"CLEAR",["no declared solid omission detected in scoped layer"]
    return key,"UNKNOWN",["required-solid evidence uncertain/incomplete"]

def merge(bundle,tier):
    exact(bundle,("schema","policy","receipts"))
    demand(bundle["schema"]==SCHEMA,"unknown schema")
    demand(tier in ("fast","deep"),"unknown tier")
    p=bundle["policy"];wanted=validate_policy(p)
    receipts=arr(bundle["receipts"],"receipts list")
    demand(len(receipts)<=MAX_RECEIPTS,"too many receipts")
    findings=[];accepted_sliced=False;seen=set()
    def add(k,state,detail):findings.append(dict(check=k,state=state,detail=detail))
    for i,r in enumerate(receipts):
        try:
            kind,d=envelope(r,p)
            if kind=="archive_region":
                # e70da560's main native probe contains synthetic control
                # paths. Native geometry cannot clear actual deposited paths.
                demand(d.get("schema")=="tmk-archived-native-region-advisory/1" and
                       d.get("manufacturing_release") is False and d.get("actual_orca_evidence") is False and
                       d.get("source_commit")==p["identity"]["source_commit"] and
                       d.get("source_step_sha256")==p["identity"]["model_sha256"] and
                       d.get("source_stl_sha256")==p["identity"]["sliced_model_sha256"],"archive source identity mismatch")
                add("native_archive_info","INFO",["native geometry/synthetic controls only; never clears actual path requirements"])
            elif kind=="sliced":
                demand(not accepted_sliced,"duplicate sliced receipt")
                state,details=sliced_receipt(r,d,p)
                accepted_sliced=True;add("ordered_wall_and_slicer",state,details)
            else:
                key,state,details=solid_receipt(r,d,p,wanted)
                if key is not None:
                    demand(key not in seen,"duplicate required region/layer receipt");seen.add(key)
                add(f"required_solid:{key}" if key is not None else "required_solid",state,details)
        except (Unknown,TypeError,ValueError,AttributeError,KeyError,OverflowError,RecursionError) as ex:
            add(f"receipt:{i}","UNKNOWN",[str(ex)])
    if not accepted_sliced:add("ordered_wall_and_slicer","UNKNOWN",["missing independently matched sliced receipt"])
    missing=sorted(set(wanted)-seen)
    if tier=="deep":
        for k in missing:add(f"required_solid:{k}","UNKNOWN",["missing required region/layer receipt"])
    states={x["state"] for x in findings}
    overall=next((s for s in ("HOLD","REVIEW","UNKNOWN") if s in states),"CLEAR")
    deferred=missing if tier=="fast" else []
    # A fast CLEAR explicitly covers the fast stage only. If required slow
    # evidence exists but is missing, complete=False. Any supplied HOLD or
    # REVIEW survives even when tier=fast.
    return dict(schema=OUT,tier=tier,evidence_mode=p["mode"],status="ADVISORY_"+overall,
                manufacturing_release=False,release_authority=False,complete=(not deferred and not missing and overall=="CLEAR"),
                clear_scope="selected fast diagnostics only" if tier=="fast" else "declared regions and ordered wall diagnostics only",
                deferred_regions=[{"id":a,"z_mm":b} for a,b in deferred],
                identity=p["identity"],findings=findings,
                interpretation="No physical print, deposition, adhesion, strength, or release verdict; identity associations are declared, not authenticated.")

def safe_merge(bundle,tier):
    try:return merge(bundle,tier)
    except (Unknown,TypeError,ValueError,AttributeError,KeyError,OverflowError,RecursionError) as ex:
        return dict(schema=OUT,tier=tier,status="ADVISORY_UNKNOWN",manufacturing_release=False,release_authority=False,complete=False,reason=str(ex))

def pairs(items):
    out={}
    for k,v in items:
        if k in out:raise Unknown("duplicate JSON key")
        out[k]=v
    return out
def parse(blob):
    return json.loads(blob,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(Unknown("nonfinite JSON")))
def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tier",required=True,choices=("fast","deep"));ap.add_argument("bundle",type=Path);ap.add_argument("--out",type=Path)
    a=ap.parse_args(argv)
    try:
        if a.bundle.stat().st_size>MAX_INPUT:raise Unknown("input budget exceeded")
        r=safe_merge(parse(a.bundle.read_bytes()),a.tier)
        payload=json.dumps(r,indent=2,allow_nan=False)+"\n"
        if a.out:
            with a.out.open("x") as f:f.write(payload)
        else:print(payload,end="")
        return {"ADVISORY_CLEAR":0,"ADVISORY_UNKNOWN":2,"ADVISORY_REVIEW":3,"ADVISORY_HOLD":4}[r["status"]]
    except (Unknown,OSError,ValueError,TypeError,OverflowError,RecursionError) as ex:
        print(json.dumps(dict(schema=OUT,status="ADVISORY_UNKNOWN",manufacturing_release=False,release_authority=False,complete=False,reason=str(ex))))
        return 2
if __name__=="__main__":raise SystemExit(main())
