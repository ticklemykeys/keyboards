"""Pure display-only schema. Authority is the isolated, verified preflight."""
from __future__ import annotations
import hashlib,json,math,re

SCHEMA="tmk.cad-display-binding.v2"
PIN="de4b448d85098906a2c27c49f44d09f434846ec9"
FAMILY="4e4e2783da942fafb6c828feaeef2f41244c21c0"
LAYOUT="2c06c6daef03d4635fbb85d3e6b5a3937b15d140"
COUNTS={"original42":42,"wide36":36,"narrow36":36,"extended54":54}
FRAME="nominal-mirrored-source-sites-not-physical-population-or-spacing"
SITE_ORDER=("hand","source_id","x","y","rotation","profile")
SITE_FIELDS=set(SITE_ORDER)

def require(cond,msg):
    if not cond:raise ValueError(msg)

def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")

def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()

def check_scope(preset,mode):
    require(type(preset) is str and preset in COUNTS,"unsupported preset")
    require(type(mode) is str and mode in ("joined","split"),"unsupported assembly mode")

def validate_sites(sites,preset):
    require(type(sites) is list and len(sites)==COUNTS[preset],"site count")
    seen=set();coords=set();hand_counts={"left":0,"right":0}
    for s in sites:
        require(type(s) is dict and set(s)==SITE_FIELDS,"site fields")
        require(type(s["hand"]) is str and s["hand"] in hand_counts,"hand")
        require(type(s["source_id"]) is str and re.fullmatch(r"(?:r[0-3]c[0-5]|thumb[1-3])",s["source_id"]),"source id")
        require(type(s["profile"]) is str and s["profile"]==("saddle" if s["source_id"].startswith("thumb") else "standard"),"profile")
        require(all(type(s[k]) in (int,float) and math.isfinite(s[k]) for k in ("x","y","rotation")),"finite numeric coordinates")
        key=(s["hand"],s["source_id"]);xy=(s["x"],s["y"])
        require(key not in seen and xy not in coords,"duplicate site or coordinate")
        seen.add(key);coords.add(xy);hand_counts[s["hand"]]+=1
    require(all(v==COUNTS[preset]//2 for v in hand_counts.values()),"hand count")
    require(sites==sorted(sites,key=lambda s:(s["hand"],s["source_id"])),"site order")

def export_display(preset,mode,source_locations):
    """Trusted in-process projection only: call from verified preflight.

    source_locations is the output of the exact locked family.locations,
    never deserialized caller input. This function creates no firmware authority.
    """
    check_scope(preset,mode)
    sites=sorted(({k:s[k] for k in SITE_ORDER} for s in source_locations),
                 key=lambda s:(s["hand"],s["source_id"]))
    validate_sites(sites,preset)
    return {"schema":SCHEMA,"cad_commit":PIN,"family_blob":FAMILY,"layout_blob":LAYOUT,
      "preset":preset,"assembly_mode":mode,"units":"mm/degrees",
      "qualification":"display-only-unverified","site_frame":FRAME,
      "sites":sites,"source_geometry_sha256":digest(sites),"firmware_mapping":None}

def validate_display(doc,preset,mode,source_locations):
    """Re-derive expected exact display from trusted source, never a supplied review."""
    expected=export_display(preset,mode,source_locations)
    require(type(doc) is dict and set(doc)==set(expected),"document fields")
    require(doc["firmware_mapping"] is None,"firmware mappings unsupported")
    require(all(doc[k]==v and type(doc[k]) is type(v) for k,v in expected.items()
                if k not in ("sites","firmware_mapping")),"scope/provenance/geometry digest mismatch")
    validate_sites(doc["sites"],preset)
    require(doc["source_geometry_sha256"]==digest(doc["sites"]),"source geometry digest mismatch")
    require(canonical(doc)==canonical(expected),"not exact source display")
    return "display-only"

def decode_json(raw):
    def pairs(items):
        d={}
        for k,v in items:
            require(k not in d,"duplicate JSON field")
            d[k]=v
        return d
    def fail(value):
        raise ValueError("nonfinite JSON number: "+value)
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=fail)
