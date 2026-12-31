#!/usr/bin/env python3
"""X1 Sentinel — demo indexer for the Maculatus testnet (read-only).

Reads the public Blockscout v2 API of the Maculatus explorer and reports
network health the way a home X1Node operator would need it:
latest height, block time, proposer concentration, tx load, and alerts.

No keys, no custody, no signing. Stdlib only.

Usage: python3 indexer.py [--blocks 500] [--json]
"""
import argparse
import collections
import json
import sys
import urllib.request
from datetime import datetime, timezone
from urllib.parse import urlencode

EXPLORER = "https://maculatus-scan.x1eco.com"
CHAIN_ID = 10778  # Maculatus testnet


def get(path, params=None):
    url = f"{EXPLORER}/api/v2/{path}"
    if params:
        url += "?" + urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "x1-sentinel-demo/0.1"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def fetch_blocks(count):
    items, params = [], {"type": "block"}
    while len(items) < count:
        page = get("blocks", params)
        items.extend(page["items"])
        nxt = page.get("next_page_params")
        if not nxt:
            break
        params = {"type": "block", **nxt}
    return items[:count]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blocks", type=int, default=500)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    stats = get("stats")
    blocks = fetch_blocks(args.blocks)
    if not blocks:
        print("ALERT: no blocks returned by explorer", file=sys.stderr)
        return 1

    proposers = collections.Counter(b["miner"]["hash"] for b in blocks)
    newest, oldest = blocks[0], blocks[-1]
    t_new = datetime.fromisoformat(newest["timestamp"].replace("Z", "+00:00"))
    t_old = datetime.fromisoformat(oldest["timestamp"].replace("Z", "+00:00"))
    span_s = (t_new - t_old).total_seconds()
    avg_block_s = span_s / max(len(blocks) - 1, 1)
    age_s = (datetime.now(timezone.utc) - t_new).total_seconds()
    tx_per_block = sum(b["transactions_count"] for b in blocks) / len(blocks)
    top_addr, top_n = proposers.most_common(1)[0]
    top_share = top_n / len(blocks)

    alerts = []
    if age_s > 60:
        alerts.append(f"STALE CHAIN: newest block is {age_s:.0f}s old")
    if len(proposers) == 1:
        alerts.append(
            "SINGLE PROPOSER: all sampled blocks share one miner/proposer "
            f"address ({top_addr}). Either block production is centralized "
            "right now, or the explorer's miner field is a relayer/sequencer "
            "address — either way, per-validator uptime cannot be verified "
            "from this field alone."
        )
    elif top_share > 0.5:
        alerts.append(f"PROPOSER CONCENTRATION: top proposer holds {top_share:.0%} of sampled blocks")

    report = {
        "network": "X1 EcoChain Maculatus testnet",
        "chain_id": CHAIN_ID,
        "explorer": EXPLORER,
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "latest_height": newest["height"],
        "latest_block_time_utc": newest["timestamp"],
        "latest_block_age_s": round(age_s, 1),
        "total_blocks": stats.get("total_blocks"),
        "total_transactions": stats.get("total_transactions"),
        "transactions_today": stats.get("transactions_today"),
        "network_utilization_pct": stats.get("network_utilization_percentage"),
        "sampled_blocks": len(blocks),
        "sample_range": [oldest["height"], newest["height"]],
        "avg_block_time_s_sampled": round(avg_block_s, 2),
        "avg_tx_per_block_sampled": round(tx_per_block, 2),
        "distinct_proposers_sampled": len(proposers),
        "top_proposer": top_addr,
        "top_proposer_share": round(top_share, 4),
        "alerts": alerts,
    }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"X1 Sentinel demo — Maculatus testnet (chain {CHAIN_ID})")
        print(f"  latest height      : {report['latest_height']:,}")
        print(f"  latest block       : {report['latest_block_time_utc']} ({age_s:.0f}s ago)")
        print(f"  total transactions : {int(report['total_transactions']):,}")
        print(f"  tx today           : {int(report['transactions_today']):,}")
        print(f"  sampled            : {len(blocks)} blocks "
              f"({oldest['height']:,}–{newest['height']:,})")
        print(f"  avg block time     : {avg_block_s:.2f}s   avg tx/block: {tx_per_block:.2f}")
        print(f"  distinct proposers : {len(proposers)} (top share {top_share:.0%})")
        for a in alerts:
            print(f"  ALERT: {a}")
        if not alerts:
            print("  no alerts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
