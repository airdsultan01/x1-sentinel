# X1 Sentinel (demo)

Read-only security monitoring for home X1Node operators and delegators on
X1 EcoChain. Never asks for seed phrases or private keys, never holds funds.

This demo indexer reads the public Maculatus testnet explorer (Blockscout v2
API, chain ID 10778) and reports network health: latest height, block time,
proposer concentration, transaction load, and alerts (stale chain, single
proposer, concentration).

## Run

```bash
python3 indexer.py            # human-readable, last 500 blocks
python3 indexer.py --json     # machine-readable
```

Stdlib only, no dependencies, no keys.

## First finding (31 Dec 2026)

Sampling 500 consecutive Maculatus blocks (heights 13,777,786–13,778,285,
~3.00s/block) showed **one single miner/proposer address for 100% of blocks**
(`0x49ec31C8C27861DF9Aa7a24C1362b6f2799CB8a0`). Either block production is
currently centralized, or the explorer's miner field is a relayer/sequencer
address. Either way, per-validator uptime — the thing a home operator most
needs to verify — cannot be confirmed from this field alone. Closing that
verification gap is exactly what X1 Sentinel is for. See
`snapshot-2026-12-31.txt` / `.json`.

## Roadmap

Node health dashboard + public status page → Telegram/email alerts (offline,
jail/slashing, stopped rewards) → contract change watcher with old-vs-new
diffs → public API. English + Indonesian interface.
