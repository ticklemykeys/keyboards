"""Stdlib only section comparison, exact nominal integration and sampled guard triage.
No CAD execution. Samples are not mathematical or physical support proof.
"""
import math,json
old_r=9.95;new_r=7.95;g=.05;rib_min=-3.;floor=4.;
def width(x,r):return 5.15+(x+r)/(r+1.2)*2.4
def top(x,r):return min(23,15+(x+r)*8.2/8)
def intsim(f,a,b):return (b-a)/6*(f(a)+4*f((a+b)/2)+f(b))
def volume(r,z):
    xs=[-r,-r+8*(23-15)/(23.2-15),g]
    return sum(intsim(lambda x:2*width(x,r)*(top(x,r)-(z+g-x)),a,b)for a,b in zip(xs,xs[1:]))
# New shoulder lower than full rib top on common X, preserve original +Y
# section from rib_min upward; shoulder adds only Y below rib_min.
xs=[-old_r,-old_r+8*(23-15)/(23.2-15),g]
rib=sum(intsim(lambda x:(width(x,old_r)-rib_min)*(top(x,old_r)-(2+g-x)),a,b)for a,b in zip(xs,xs[1:]))
xs=[-new_r,-new_r+8*(23-15)/(23.2-15),g]
shoulder=sum(intsim(lambda x:(width(x,new_r)+rib_min)*(top(x,new_r)-(floor+g-x)),a,b)for a,b in zip(xs,xs[1:]))
old=volume(old_r,2);new=rib+shoulder
n=(math.sin(math.pi/4)*math.cos(math.radians(20)),math.sin(math.pi/4)*math.sin(math.radians(20)),math.cos(math.pi/4));u=(math.cos(math.pi/4)*math.cos(math.radians(20)),math.cos(math.pi/4)*math.sin(math.radians(20)),-math.sin(math.pi/4));v=(-math.sin(math.radians(20)),math.cos(math.radians(20)),0);s=(-7.5,-.95,5.8);r=6.01/2+1.35

def stock(q):x,y,z=q;return x>=g and abs(y)<=9 and 0<=z<=23

def tongue(q,R,z0):x,y,z=q;return -R<=x<=g and abs(y)<=width(x,R) and z0+g-x<=z<=top(x,R)
def was(q):return stock(q)or tongue(q,old_r,2)
def now(q):return stock(q)or(q[1]>=rib_min and tongue(q,old_r,2))or tongue(q,new_r,floor)
count=loss=old_miss=0
for i in range(121):
 t=4+6*i/120
 for radial in (.25,.5,.75,1.):
  for j in range(720):
   a=2*math.pi*j/720;q=tuple(s[k]+t*n[k]+radial*r*(math.cos(a)*u[k]+math.sin(a)*v[k]) for k in range(3));count+=1;old_miss+=not was(q);loss+=was(q)and not now(q)
report={'status':'UNEXECUTED source-only section and sample intent','old_generic_tongue_only_mm3':old,'full_raised_original_depth_tongue_mm3':volume(old_r,4),'new_asymmetric_tongue_only_mm3':new,'new_rib_mm3':rib,'new_raised_shoulder_below_rib_mm3':shoulder,'nominal_tongue_volume_loss_pct':100*(1-new/old),'structural_sections':{'rib_reach_mm':old_r,'rib_full_depth_plateau_mm':3.,'raised_shoulder_reach_mm':new_r,'raised_shoulder_full_depth_plateau_mm':3.,'rib_lower_y_mm':rib_min,'receiver_rib_lower_y_mm':rib_min-.25,'shoulder_floor_mm':floor,'receiver_shoulder_floor_mm':floor-.25,'canonical_column_stack_nominal_top_mm':2.9,'nominal_vertical_wall_on_raised_shoulder_mm':floor-.25-2.9},'unchanged_insert_guard_analytic_samples':{'count':count,'baseline_outside_nominal_stock_or_tongue':old_miss,'new_loss_of_baseline_supported_samples':loss,'scope':'sampled analytic nominal tongue/stock only, not native material proof, excludes fillets, pads and hardware cuts'},'nominal_Z_contact_moves':{'negative_low_x_shift_mm':1.4,'negative_low_z_shift_mm':.6,'positive_low_unchanged':True,'high_new_Y_center_mm':3.5,'high_original_XZ_unchanged':True},'nominal_wrench_proxy':{'rank':6,'reaction_fractions':[.344,.103,.260,.281,.384,.242],'source':'actual old contact centers with proposed coordinate changes only; require newly measured native rank and compression'},'real_source_lane':'At prior balanced P local seam col0 diagonal y≈−5.32; conservative projected preferred radius upper y≈−3.47; nominal receiver rib lower y−3.25, ≈.22 gap. Exact route and guard not narrowed; root fillet and whole route required. Prior access warning remains RED.'}
print(json.dumps(report,indent=2))
