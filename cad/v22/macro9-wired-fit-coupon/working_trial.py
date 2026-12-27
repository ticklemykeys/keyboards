"""Prospective local port/bay delta on exact current working BREP only.
Pure receipt verification; future guard and separate local cut callables.
No full body mutation, key recuts, STEP export or identity/release.
"""
from pathlib import Path
import hashlib,json,math,zipfile
ARCHIVE='17039c2d75eaab9a03a33744962f44fba9d96daaf4b7b6e70d8529cc703ed8ea'
PROOF='17ef46cef0fc11fd3f49a06c5f1c039034c76560fc88e283b5c9f7678731e5bf'
BODY='10e3d907d859760b469b866ed1353d4c5ed597d311919fb5c5e93c394bf82c85'
COVER='67bddf598459654d8bee4dab4a897dc5c1fcbb3b21c958be451bd84fc010f52d'
KERNEL='683e1577206f6d3cea64ffb2f18d2de52e30ee9ae4a511f684274b746c023ee5'
COMMIT='2bf244e648d6aa3041e983991f8b86fb84062b3f'
DIGEST='48a16f6156d1e87241d4fe31fdb05da9d9618a650ff955ec7cf17553d0c35fef'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def h(b):return hashlib.sha256(b).hexdigest()
def sha(p):return h(Path(p).read_bytes())
def verify_working_archive(path):
 need(sha(path)==ARCHIVE,'exact current working archive required')
 with zipfile.ZipFile(path)as z:
  names=z.namelist();m=json.loads(z.read('manifest.json'));need(len(names)==len(set(names))and set(names)==set(m['files'])|{'manifest.json'},'working archive inventory')
  for k,v in m['files'].items():need(h(z.read(k))==v,'working member hash '+k)
  need(m['files']['proof.json']==PROOF and m['files']['mounted-body-WORKING-UNQUALIFIED.brep']==BODY and m['files']['recessed-cover-WORKING-UNQUALIFIED.brep']==COVER,'actual working identity')
  p=json.loads(z.read('proof.json'))
 need(p['native_executed']is True and p['working_geometry_clear']is True and p['native_body_cover_gates_complete']is True and p['passed']is False and p['print_eligible']is False and p['release']is False and p['identity_reserved']is False,'wrong working evidence scope')
 t=p['expected_token'];need(t['repo_commit']==COMMIT and t['source_files_digest']==DIGEST and t['no_registry']is True and t['no_release']is True and p['mapped_kernel_sha256']==KERNEL,'wrong source/runtime')
 ops=p['native']['ops'];w=p['native']['witnesses'];need(len(ops)==61 and len(w)==32,'working operation inventory')
 for r in ops:
  need(r['native_operation_performed']is True and r['status']=='native_nd_pass'and r['completed']is True and r['non_destructive_before']is True and r['non_destructive_after']is True and r['has_errors']is False and r['has_warnings']is False and r['null_result']is False and r['valid_result']is True and r['failures']==0 and r['alarms']==r['warning_count']==0 and math.isfinite(r['native_default_fuzzy'])and r['native_final_fuzzy']==r['native_default_fuzzy'],'working native report rejected')
 need(all(x['audit_exit']==0 and x['report']['components']==1 and all(x['report'][k]==0 for k in ('degenerate','boundary','nonmanifold','winding_conflicts'))for x in p['working_raw'])and len(p['working_raw'])==2,'working raw gate')
 marker=[x for x in w if x['name'].startswith('marker-')]
 need([x['name']for x in marker]==[f'marker-{i}'for i in range(9)]and all(abs(x['actual_volume_mm3']-x['expected'])<1e-10 for x in marker),'working marker guard')
 return p
def profile_tool(native):
 from fit_coupon import USB_PEAK
 # New additional front bay extension and source-authored peaked USB.
 ext=native.bay_profile(-40.2,-40.0)
 wire=native.cq.Wire.makePolygon([native.V(x,-43.,z)for x,z in USB_PEAK],close=True)
 port=native.validated(native.cq.Solid.extrudeLinear(wire,[],native.V(0,3.3,0)))
 tool=native.op("fuse",ext,port,"candidate local front widening tool",True)
 # Remove the authored -.1 overcut below source Z0 from the CASE-only tool,
 # so it cannot falsely authorize plate material removal.
 return native.op("common",tool,native.box(-45,-43.1,0,24,3.5,18),"candidate case-only Z0 clip",True)
def actual_guard(native,archive,body_file,cover_file):
 """Guard-only local native review against exact working BREP. External
 launcher must first authorize exact runtime/mapped kernel and input custody.
 The BREP files must be extracted as exact immutable bytes by that launcher.
 """
 proof=verify_working_archive(archive);need(sha(body_file)==BODY and sha(cover_file)==COVER,'working BREP bytes mismatch')
 cq=native.cq;body=native.validated(cq.Shape.importBrep(str(body_file)));cover=native.validated(cq.Shape.importBrep(str(cover_file)))
 for s,name in ((body,'mounted-body'),(cover,'recessed-cover')):
  ck=next(x for x in proof['working_checkpoints']if x['name']==name);b=s.BoundingBox();bb=[b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax]
  need(len(s.Shells())==1 and len(s.Faces())==ck['face_count']and all(abs(a-b)<1e-6 for a,b in zip(bb,ck['bbox_mm'])),'working BREP native identity')
 tool=profile_tool(native)
 # Source key tools rebuilt, but no key cuts on actual body. This is a new
 # delta tool, so prior baseline clearance cannot simply be reused.
 pilot=native.mx
 n=native.validated(pilot.build(marker_diameter=.05));keys=[(x,y)for y in (-19,0,19)for x in (-10,9,28)]
 for i,(x,y)in enumerate(keys):
  key=n.translate((x,y,0));marker=cq.Solid.makeCylinder(.025,.5,native.V(x-.635,y+3.81,2.2))
  for role,shape in (('key',key),('marker',marker)):
   native.empty(native.op("common",shape,tool,f"new delta {role}-{i}"),f"new delta {role}-{i}")
 for i,(x,y)in enumerate(((-38,34),(35,36),(-10,-36),(35,-36))):
  m=cq.Solid.makeCylinder(6,12,native.V(x,y,0));native.empty(native.op("common",m,tool,f"new delta M4-{i}"),f"new delta M4-{i}")
 native.empty(native.op("common",cover,tool,"new delta cover"),"new delta cover")
 # Restrict exact current BREP to actual 26 mm-wide bay crop. No global edits.
 crop=native.box(-46,-42.1,0,26,39.3,18)
 local=native.op("common",body,crop,"actual local control crop",True)
 cover_crop=native.op("common",cover,native.box(-46,-42.1,-2,26,39.3,6),"actual local cover crop",True)
 removable=native.op("common",local,tool,"actual required local removal",True)
 need(sha(body_file)==BODY and sha(cover_file)==COVER,'working input changed')
 return {'local_before':local,'local_cover':cover_crop,'candidate_tool':tool,'expected_removal':removable,'scope':'actual local guard only; no actual case cut'}
def controlled_local_cut(native,qualified):
 """Separate authorized local cut only, after guard and external review."""
 old=qualified['local_before'];cut=native.op("cut",old,qualified['candidate_tool'],"one local port widening",True)
 removed=native.op("cut",old,cut,"actual local removed")
 added=native.op("cut",cut,old,"actual local added")
 native.empty(added,"local unexpected additions")
 exp=qualified['expected_removal']
 for a,b,label in ((removed,exp,'removed-minus-intended'),(exp,removed,'intended-minus-removed')):
  native.empty(native.op("cut",a,b,label),label)
 # Actual nominal 13.2 mm swept plug box; not an actual purchased plug.
 sweep=native.box(-39.6,-74.7,.2,13.2,34.99,6.4)
 for name,s in (('local case',cut),('local cover',qualified['local_cover'])):
  native.empty(native.op("common",s,sweep,"nominal plug sweep "+name),"nominal plug sweep "+name)
 return {'local_candidate':cut,'local_cover':qualified['local_cover'],'scope':'local changed native geometry review only; no full body integration or measured plug claim'}
