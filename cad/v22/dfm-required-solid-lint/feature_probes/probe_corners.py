"""Generic native dihedral exercise. No user shape or release rule."""
import math,time
import cadquery as cq
base=cq.Workplane("XY").box(24,16,6,centered=(True,True,False))
for name,shape in [("sharp",base),("R1.5_vertical",base.edges("|Z").fillet(1.5)),("C0.8_top",base.faces(">Z").edges().chamfer(.8))]:
 s=shape.val(); assert s.isValid()
 edge_rows=[]; all_rows=[]; unknown=0
 t=time.perf_counter(); adjacency=[(f,list(f.Edges())) for f in s.Faces()]
 for i,e in enumerate(s.Edges()):
   adjacent=[f for f,fe in adjacency if any(e.wrapped.IsSame(x.wrapped) for x in fe)]
   if len(adjacent)!=2:
      unknown+=1; continue
   angles=[]
   try:
      for q in [.25,.5,.75]:
          pos=e.positionAt(q)
          va=adjacent[0].normalAt(pos);vb=adjacent[1].normalAt(pos)
          d=max(-1.,min(1.,va.dot(vb)))
          angles.append(math.degrees(math.acos(d)))
   except Exception as err:
      unknown+=1; continue
   b=e.BoundingBox()
   # Explicit candidate comfort edges: vertical, span the z=[.5,5] wall band.
   vertical=b.xlen<1e-7 and b.ylen<1e-7 and b.zmin<.500001 and b.zmax>4.999999
   row={"index":i,"max_normal_jump_deg":max(angles),"bbox":[b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax],
        "faces":[f.geomType() for f in adjacent]}
   all_rows.append(row)
   if vertical: edge_rows.append(row)
 assert unknown==0, (name,unknown)
 assert len(edge_rows)==(8 if name=="R1.5_vertical" else 4)
 assert all(abs(r["max_normal_jump_deg"]-(0 if name=="R1.5_vertical" else 90))<1e-4 for r in edge_rows)
 print(name, "edges",len(s.Edges()),"unknown",unknown,"elapsed_ms",round((time.perf_counter()-t)*1000,3),
       "vertical_band_edges",len(edge_rows),"normal_jump_values_deg",[round(r['max_normal_jump_deg'],5) for r in edge_rows],
       "all_edge_jumps_deg",sorted({round(r['max_normal_jump_deg'],4) for r in all_rows}),
       "first_vertical",edge_rows[0] if edge_rows else None)
