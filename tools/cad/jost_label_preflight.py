"""Optional Jost Bold preflight; use the unchanged historical native label helper.

No geometry, registry or release writes. Output folder contains a local font
derivative and evidence only; apply_label/export_verified still required.
"""
from argparse import ArgumentParser
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
from types import SimpleNamespace

SOURCE_FONT_SHA = '91be837d35c480fed6cf2eeab95f78f5d868dbce9bdfcbfcc065bd053be47f1b'
HELPER_SHA = {
    'part_label.py': '7da644fb051185d9dbcf4b136683e6bf6ed1b40b78ed190552cd2cb606aee4bf',
    'normalize_part_label_font.py': '483092ec8a0e0541409e347da7e85f2420fe52c286697cc65941e0bc721ef6ce',
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(source, original, out, specs):
    source, original, out = map(Path.resolve, (source, original, out))
    require(digest(original) == SOURCE_FONT_SHA, 'wrong original Jost Bold TTF hash')
    for name, expected in HELPER_SHA.items():
        require(digest(source / name) == expected, f'changed pinned helper: {name}')
    require(importlib.metadata.version('skia-pathops') == '0.9.2', 'use skia-pathops 0.9.2')
    sys.path.insert(0, str(source))
    import part_label as L
    from normalize_part_label_font import normalize

    # Diagnostic fixture uses no permanent ID. Real input specs must be
    # supplied by the caller; the old helper retains authority for validation.
    if specs:
        cases = []
        for file in specs:
            spec = L.LabelSpec(**json.loads(file.read_text()))
            require(spec.font_family == 'Jost', 'explicit font_family Jost required')
            require(spec.nozzle_mm == .4, 'this optional profile is the .4 nozzle screen')
            t, pose = L.validate_spec(spec)
            cases.append((file.name, spec, L.lines_for(spec, t), pose, digest(file)))
    else:
        spec = SimpleNamespace(origin=(0,0,0), normal=(0,0,1), x_dir=(1,0,0),
                               print_transform=L.IDENTITY, tracking_mm=.8,
                               stroke_mm=.8, nozzle_mm=.4, edge_land_mm=1.)
        cases = [('diagnostic TEST 69', spec, [('TEST 69', 6.55913, 0.)],
                  L.normalized_vectors(spec), None),
                 ('diagnostic J04', spec, [('J04', 8.2, 0.)],
                  L.normalized_vectors(spec), None)]
    texts = [t for _, _, lines, _, _ in cases for t, _, _ in lines]
    require(not out.exists(), 'use a new output directory')
    out.mkdir(parents=True)
    font = out / 'labels.ttf'
    manifest = font.with_suffix('.json')
    normalization = normalize(original, font, 'Jost', texts+['T'])
    rows = []
    for name, spec, lines, pose, spec_sha in cases:
        text = ' '.join(t for t, _, _ in lines)
        record = L.font_record(font, 'Jost', text, original, manifest)
        # line_shapes retains line-spacing and real line-height gates when the
        # input is a caller spec. The diagnostic spec has the same attributes.
        outline = L.line_shapes(font, spec, lines)
        line_rows = []
        for t, size, y in lines:
            shape = L.flat_outline(font, size, t, spec.tracking_mm)
            b = shape.BoundingBox()
            # Separate actual cap reference: text-line height can contain a
            # minus sign, digit or punctuation. No nominal-size assertion.
            cap = L.flat_outline(font, size, 'T', spec.tracking_mm).BoundingBox().ylen
            require(cap >= 4-1e-5, 'actual cap height below 4 mm')
            require(b.ylen >= 4-1e-5, 'actual line height below 4 mm')
            screens = L.projected_screen(L.prism(shape, .4, 0), [.4, spec.stroke_mm])
            line_rows.append({'text':t, 'nominal_size_mm':size, 'line_height_mm':b.ylen,
                              'actual_T_cap_height_mm':cap, 'width_mm':b.xlen,
                              'line_offset_mm':y, 'screen':screens})
        b = outline.BoundingBox()
        rows.append({'name':name, 'spec_sha256':spec_sha, 'font':record, 'print_normal':pose[4].tolist(),
                     'lines':line_rows, 'required_rectangle_with_edge_land_mm':
                     [b.xlen+2*spec.edge_land_mm, b.ylen+2*spec.edge_land_mm]})
    negatives = []
    if not specs:
        # Same unchanged native proof gates; no physical print assertion.
        small = L.flat_outline(font, 6.8, 'J04', .8)
        require(not L.projected_screen(L.prism(small,.4,0),[.4,.8],strict=False)['passed'],
                'expected below-limit J04 counter to fail')
        negatives.append('undersized J04 at 6.8 rejected')
        bad = SimpleNamespace(**vars(spec))
        bad.print_transform=((1,0,0,0),(0,-1,0,0),(0,0,-1,0),(0,0,0,1))
        try:
            L.normalized_vectors(bad)
        except ValueError as exc:
            require('upward-facing' in str(exc), 'unexpected print-pose failure')
            negatives.append('down-facing print normal rejected')
        else:
            raise ValueError('down-facing mark accepted')
    payload = {'schema':'tmk.jost-label-preflight.v1', 'source_helper_sha256':HELPER_SHA,
               'font_source_sha256':SOURCE_FONT_SHA,
               'tool_versions':{pkg:importlib.metadata.version(pkg) for pkg in ('cadquery','fonttools','skia-pathops','numpy','scipy','pillow')},
               'normalization':normalization, 'manifest_sha256':digest(manifest),
               'rows':rows, 'negative_fixtures':negatives,
               'scope':'native glyph + print-normal preflight only; no actual part/guard/physical check', 'release':False}
    (out/'preflight.json').write_text(json.dumps(payload,indent=2)+'\n')
    return payload


def main():
    a=ArgumentParser(description=__doc__)
    a.add_argument('--helper-dir',type=Path,required=True)
    a.add_argument('--font',type=Path,required=True)
    a.add_argument('--out',type=Path,required=True)
    a.add_argument('--spec',type=Path,nargs='+',help='caller-authored actual label specs; omit for diagnostic fixture')
    q=a.parse_args()
    run(q.helper_dir,q.font,q.out,q.spec)
    print(q.out/'preflight.json')


if __name__ == '__main__':
    main()
