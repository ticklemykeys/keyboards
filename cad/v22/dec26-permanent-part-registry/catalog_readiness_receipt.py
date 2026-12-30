"""Read-only provenance/readiness receipt of the frozen part catalog.

Prints JSON to stdout; never allocates, selects, builds or publishes a part.
Use --isolated-review-branch for explicitly labelled source review only.
"""
from collections import Counter
from pathlib import Path
import argparse
import json

import authority_writer as W
import canonical_replay as U
import catalog_cutover_plan as P
import registry as R

SCHEMA = 'tmk.catalog.readiness-receipt.v1'


def counts(rows):
    return {
        'rows': len(rows),
        'active': sum(r['active'] is True for r in rows),
        'retired': sum(r['active'] is False for r in rows),
        'engineering_status': dict(sorted(Counter(r['status'] for r in rows).items())),
        'physical_status': dict(sorted(Counter(r['physical_status'] for r in rows).items())),
        'label_status': dict(sorted(Counter(r['label']['status'] for r in rows).items())),
        'native_asset_record_present': sum(r['current_native_assets'] is not None for r in rows),
        'release_count': sum(r['release'] is True for r in rows),
    }


def receipt(loaded, current):
    """Consume exact disabled-checkout replay only, not arbitrary catalog JSON.

    Scope is supplied by the loader; a mixed-policy fixture or activated
    authority cannot be accepted as a frozen readiness receipt.
    """
    current = Path(current).resolve()
    R.need(type(loaded.get('verified_main')) is bool and loaded.get('allocation_enabled') is False,
           'expected disabled checkout replay scope')
    R.need(P.git(current, 'rev-parse', 'HEAD') == loaded['head'], 'stale checkout after replay')
    if loaded['verified_main']:
        R.need(P.git(current, 'rev-parse', 'refs/remotes/origin/main') == loaded['head']
               and not P.git(current, 'status', '--porcelain'), 'main changed after replay')
    lock = loaded['lock']
    delta = loaded['delta']
    rows = loaded['rows']
    catalog = loaded['catalog']
    raw = W.raw_rows(rows)
    R.need(lock == W.initial_head() and len(rows) == P.STOP_COUNT
           and R.sha(raw) == P.STOP_BYTES and not loaded['event_bytes']
           and delta == {'schema': 'tmk.catalog.authoritative-deltas.v1',
                         'historical_head': P.STOP_HEAD, 'records': []},
           'fixture or non-frozen ledger cannot produce a receipt')
    # Re-read the exact committed source files; no arbitrary local JSON.
    pins = {}
    parsed = {}
    for name in ('authority.json', 'catalog-deltas.json', 'reservations/current-head.json'):
        data = W.read_committed(current, P.REG + name)
        pins[name] = {'path': P.REG + name, 'git_blob': R.blob(data), 'sha256': R.sha(data)}
        parsed[name] = R.parse(data)
    authority = parsed['authority.json']
    R.need(authority['state'] == 'SOLE_CANONICAL_AUTHORITY'
           and authority['allocation_enabled'] is False and authority['release'] is False
           and authority['authoritative_repository'] == P.CURRENT
           and authority['authoritative_branch'] == 'main'
           and parsed['catalog-deltas.json'] == delta
           and parsed['reservations/current-head.json'] == lock,
           'authority changed or enabled')
    heritage_raw, heritage_pin = loaded['resolver'].upstream.immutable(R.SUCCESSOR)
    R.need(R.blob(heritage_raw) == P.PINS[R.SUCCESSOR]
           and R.parse(heritage_raw) == loaded['heritage'] == catalog,
           'catalog differs from exact pinned frozen source')
    parts = catalog['parts']
    R.need(len(parts) == len({r['part_number'] for r in parts}) == 155
           and all(r['release'] is False for r in parts), 'unexpected catalog identity/release state')
    # "variant" is an explicit source field, NOT an inferred product family.
    # This historic catalog has no product-family field, distinct from fit_family.
    by_variant = {}
    for row in parts:
        variant = row.get('variant')
        R.need(isinstance(variant, str) and bool(variant), 'missing explicit source variant')
        by_variant.setdefault(variant, []).append(row)
    purchased = catalog['purchased_components']
    return {
        'schema': SCHEMA,
        'scope': 'disabled_authority' if loaded['verified_main'] else 'isolated_review',
        'allocation_enabled': False,
        'release': False,
        'provenance': {
            'current_repository': P.CURRENT,
            'checkout_commit': loaded['head'],
            'verified_main': loaded['verified_main'],
            'historical_repository': P.UPSTREAM,
            'historical_catalog': {
                'commit': heritage_pin['commit'], 'path': R.SUCCESSOR,
                'git_blob': R.blob(heritage_raw), 'sha256': R.sha(heritage_raw),
            },
            'committed_authority_files': pins,
            'historical_frozen_commit': authority['legacy_frozen_commit'],
            'ledger_events': len(rows),
            'ledger_head_sha256': lock['head_sha256'],
            'ledger_bytes_sha256': R.sha(raw),
            'delta_records': len(delta['records']),
        },
        'catalog': counts(parts),
        'product_family': {'status': 'unknown_not_explicitly_recorded'},
        'by_source_variant': {k: counts(v) for k, v in sorted(by_variant.items())},
        'purchased_component_candidates': {
            'rows': len(purchased),
            'vendor_field_present': sum(bool(r.get('vendor')) for r in purchased),
            'sku_field_present': sum(bool(r.get('sku')) for r in purchased),
            'quantity_field_present': sum(r.get('quantity') is not None for r in purchased),
            'verified_bom': False,
        },
        'limitations': [
            'Counts describe frozen source records, not current hardware or released parts.',
            'Source variant is not product family; no family or BOM mapping is inferred.',
            'Nonempty SKU/vendor fields do not establish an exact manufacturer part or installed component.',
            'Native asset record presence is not geometry or physical qualification.',
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upstream-repo', required=True, type=Path)
    parser.add_argument('--current-repo', required=True, type=Path)
    parser.add_argument('--expected-git-head', required=True)
    parser.add_argument('--isolated-review-branch', action='store_true')
    args = parser.parse_args()
    loaded = U.load_disabled_checkout(
        args.upstream_repo, args.current_repo, args.expected_git_head,
        require_main=not args.isolated_review_branch,
    )
    print(json.dumps(receipt(loaded, args.current_repo), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
