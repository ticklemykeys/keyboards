"""Read-only catalog HTML/JSON preview from an exactly replayed authority.

Prints to stdout. Does not run CAD, publish, allocate, change registry history,
or assert a release. Historical source stays pinned to the historical repo.
"""
from pathlib import Path
from html import escape
import argparse,json
import canonical_replay as U
import registry as R
from catalog_review_gate import source_url

def display_fit(m):
    delta=m.get('signed_delta')
    return {'family':m['fit_family'],'profile':m['fit_profile'],
            'display':m.get('fit_display_profile'),'label':m.get('fit_label_text'),
            'dimension':m['nominal_clearance_dimension'],
            'absolute_mm':m['nominal_clearance_value'],
            'signed_delta_mm':delta,'nominal_mm':m['nominal_reference']['value'],
            'calibration_coupon_ids':list(m.get('calibration_coupon_ids',[]))}

def view_data(catalog,state,heritage,*,scope):
    """Consume only output of verified canonical/mixed replay, never raw input."""
    R.need(scope in ('disabled_authority','isolated_review','fixture_only'),'unknown catalog scope')
    rows=[]
    for row in sorted(catalog['parts'],key=lambda r:r['part_number']):
        p=row['part_number'];selected=R.idkey(p,row['revision'])
        latest=state['current_reservations'].get(p)
        R.need(selected in state['revisions'] and latest in state['revisions']
               and state['revisions'][latest]['geometry_key']==row['geometry_key']
               and state['revisions'][selected]['geometry_key']==row['geometry_key'],
               'catalog row does not match replayed revision identities')
        R.need(row['release'] is False,'this preview cannot promote or claim release')
        rows.append({'part_number':p,'selected_revision':row['revision'],
            'latest_reserved_revision':state['revisions'][latest]['revision'],
            'next_revision':state['next_revision'].get(p),'name':row['name'],
            'category':row['category'],'variant':row['variant'],'active':row['active'],
            'label_text':row['label']['text'],'label_status':row['label']['status'],
            'source_url':source_url(row,heritage),
            'fits':[display_fit(m) for m in row.get('fit_memberships',[])],
            'release':False,'native_assets':'not_certified_by_catalog_preview'})
    groups=[]
    for g in catalog['fit_groups']:
        groups.append({'family':g['fit_family'],'interface':g['matched_interface'],
                       'instruction':g['selection_instruction'],
                       'profiles':[display_fit(p|{'fit_family':g['fit_family'],
                                                  'nominal_clearance_dimension':g['nominal_clearance_dimension']})
                                   for p in g['profiles']]})
    return {'schema':'tmk.catalog.read-only-preview.v1','scope':scope,'allocation_enabled':False,
            'release':False,'parts':rows,'fit_groups':groups,
            'reserved_part_numbers':sorted(state['reserved_ids'])}

def fit_text(f):
    d=f['signed_delta_mm']
    delta='NOM' if d==0 else f'{d:+.2f} mm'
    return f'{f["family"]}: {delta} · absolute {f["absolute_mm"]:.2f} mm · {f["dimension"]}'

def render(data):
    H=lambda v:escape(str(v),quote=True)
    rows=data['parts'];groups=data['fit_groups']
    out=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
         '<title>TMK · Part catalog preview</title>',
         '''<style>
:root{color-scheme:light dark;--muted:#727981;--line:#7777;--accent:#e97042}
*{box-sizing:border-box}body{font:15px/1.45 system-ui,sans-serif;margin:0 auto;padding:2rem 1rem;max-width:78rem}
h1{font-size:clamp(2rem,5vw,3.6rem);letter-spacing:-.05em;line-height:.95;margin:.5rem 0}
h2{margin:2.4rem 0 .5rem}.kicker{font:600 .9rem ui-monospace,monospace;color:var(--accent)}
p{max-width:70ch}.warning{border-left:4px solid var(--accent);padding:.5rem 1rem;background:#e9704216}
input{font:inherit;padding:.65rem .8rem;width:min(100%,36rem);border:1px solid var(--line);border-radius:.5rem}
.wrap{overflow:auto}table{width:100%;border-collapse:collapse;text-align:left;min-width:47rem}
th,td{padding:.75rem .55rem;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:.8rem;text-transform:uppercase;letter-spacing:.08em}
.mono{font-family:ui-monospace,monospace}small{color:var(--muted);display:block}
.badge{font-size:.75rem;font-weight:600;border:1px solid var(--line);border-radius:.4rem;padding:.15rem .35rem}
a{color:inherit;text-underline-offset:.15em}.fit{display:block;font-size:.82rem;padding:.12rem 0}
section{border:1px solid var(--line);padding:1rem;border-radius:.5rem;margin:.75rem 0}
[hidden]{display:none!important}
</style>''',
         '<main><p class="kicker">TICKLEMYKEYS / ENGINEERING REGISTER</p><h1>Part catalog.</h1>',
         f'<p class="warning"><strong>{H(data["scope"].replace("_"," ").upper())}</strong> · {len(rows)} catalog IDs, {len(groups)} fit families. No printable release or current native asset is certified by this preview.</p>',
         '<label for="q">Find parts by number, name, variant or fit</label><br><input type="search" id="q" placeholder="e.g. macro15 or TMK-9005"><p id="count" aria-live="polite"></p>',
         '<div class="wrap"><table><thead><tr><th>Identity</th><th>Part</th><th>Fit</th><th>Mark / source</th></tr></thead><tbody>']
    for r in rows:
        text=''.join('<span class="fit">'+H(fit_text(f))+'</span>' for f in r['fits']) or '<small>Nonfit part</small>'
        latest=r['latest_reserved_revision'];selected=r['selected_revision']
        out.append(f'<tr class="part"><td class="mono"><strong>{H(r["part_number"])} {H(selected)}</strong>'
                   f'<small>Latest reserved: {H(latest)}</small>'
                   f'<small>Next revision: {H(r["next_revision"] or "—")}</small></td>'
                   f'<td><strong>{H(r["name"])}</strong><small>{H(r["variant"])} · {H(r["category"])}</small>'
                   f'<span class="badge">{"Active" if r["active"] else "Retired"}</span></td>'
                   f'<td>{text}</td><td><span class="mono">{H(r["label_text"])}</span>'
                   f'<small>{H(r["label_status"])}</small><a href="{H(r["source_url"])}">Immutable source</a></td></tr>')
    out+=['</tbody></table></div><h2>Fit families</h2>']
    for g in groups:
        out.append(f'<section><strong>{H(g["interface"])}</strong><p>{H(g["instruction"])}</p><ul>')
        for f in g['profiles']:
            out.append(f'<li>{H(fit_text(f))}<small>Coupons: {H(", ".join(f["calibration_coupon_ids"]))}</small></li>')
        out.append('</ul></section>')
    out.append('<h2>Reserved identities</h2><p class="mono">'+H(', '.join(data['reserved_part_numbers']))+'</p>')
    out.append('''<script>
const q=document.getElementById('q'), rows=[...document.querySelectorAll('.part')], count=document.getElementById('count');
function filter(){const v=q.value.toLowerCase().trim();let n=0;rows.forEach(r=>{r.hidden=!r.textContent.toLowerCase().includes(v);if(!r.hidden)n++});count.textContent=n+' / '+rows.length+' parts';}q.addEventListener('input',filter);filter();
</script></main>''')
    return '\n'.join(out)+'\n'

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--upstream-repo',type=Path,required=True);ap.add_argument('--current-repo',type=Path,required=True)
    ap.add_argument('--expected-git-head',required=True);ap.add_argument('--isolated-review-branch',action='store_true')
    ap.add_argument('--format',choices=('html','json'),default='html')
    q=ap.parse_args()
    loaded=U.load_disabled_checkout(q.upstream_repo,q.current_repo,q.expected_git_head,require_main=not q.isolated_review_branch)
    data=view_data(loaded['catalog'],loaded['state'],loaded['heritage'],
                   scope='isolated_review' if q.isolated_review_branch else 'disabled_authority')
    print(render(data) if q.format=='html' else json.dumps(data,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
