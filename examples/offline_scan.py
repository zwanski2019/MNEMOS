"""Run the deterministic MNEMOS scanner over the offline sandbox corpus.

No database, no network, no model: this is the first stage of the cycle on its
own, so you can see what the scanner observes on each pass before memory
decides what is new. Run from the repo root after `make install`:

    .venv/bin/python examples/offline_scan.py
"""
from mnemos_recon.sandbox import ROOT_DOMAIN, pass_assets
from mnemos_recon.scanner import scan


def observations(pass_no: int):
    out = []
    for asset in pass_assets(pass_no):
        out.extend(scan(asset.host, asset.url, asset.body))
    return out


first = observations(1)
second = observations(2)
seen = {(o.host, o.kind, o.detail) for o in first}

print(f"estate: {ROOT_DOMAIN} (offline fixture)")
for label, obs in (("pass 1", first), ("pass 2", second)):
    print(f"\n{label}: {len(obs)} observations")
    for o in obs:
        new = "" if label == "pass 1" or (o.host, o.kind, o.detail) not in seen else "  (seen in pass 1)"
        print(f"  {o.severity:<8} {o.kind:<9} {o.host:<28} {o.detail[:56]}{new}")
