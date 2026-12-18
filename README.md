# WeightWatch — Bittensor Incentive Stress Lab & Weight Auditor

**Track 2: Developer Tools and Infrastructure** · 2026 Bittensor Global
Hackathon (HackQuest) · Built during the hackathon window (started
18 Dec 2026); no pre-existing project code.

Subnet incentive mechanisms fail in predictable ways — weight-copying,
collusion rings, Sybil swarms, stake whales — but designers usually
discover it on testnet or mainnet, after emissions have already been
gamed. WeightWatch lets you **stress-test the mechanism offline and
audit any epoch snapshot in seconds**, with zero dependencies.

## Quick start (Python ≥ 3.10, nothing to install)

```bash
python -m weightwatch demo                 # audit all 5 scenarios
python -m weightwatch simulate collusion --audit
python -m weightwatch analyze examples/collusion.json \
    --html reports/collusion-report.html --fail-on 60   # CI gate: exit 2
python -m unittest discover -s tests       # 9 tests
```

Actual output of `demo` (seed 7):

```
scenario            risk  verdict
honest                 0  HEALTHY
weight-copying        64  HIGH RISK
collusion             64  HIGH RISK
sybil                 65  HIGH RISK
whale                 35  ELEVATED
```

## What it detects

| Finding | Signal |
|---|---|
| `WEIGHT_COPYING` | validator pairs with near-identical weight vectors |
| `COLLUSION_CLUSTER` | ≥3 validators in a high-similarity cluster |
| `STAKE_DOMINANCE` | one validator ≥34% of stake (≥50% scores higher) |
| `LOW_EFFECTIVE_VALIDATORS` | 1/HHI of stake < 5 — thinner consensus than UID count suggests |
| `REWARD_CONCENTRATION` | top-5 miners ≥90% of stake-weighted score |
| `SELF_DEALING` | validator puts ≥50% of its weight on its own miner UID |

Plus metrics: stake/miner HHI, miner Gini, reward entropy, top-1/top-5
miner share, effective validator count, and a self-contained HTML
report (open `reports/collusion-report.html` — no server, no assets).

### The honest-validator problem (why thresholds adapt)

Naive similarity thresholds false-positive: honest validators scoring
the same miners *should* agree. In our simulator the median pairwise
cosine of an honest epoch is ≈0.87–0.93, so a fixed 0.95 "collusion"
threshold flags healthy subnets. WeightWatch therefore sets its
copy/cluster thresholds **relative to the epoch's own median cosine**
(floors 0.98 / 0.97, caps 0.995 / 0.99). Across 50 seeds per scenario:
honest epochs stayed below the "elevated" line in 49/50 runs, while
weight-copying, collusion, and Sybil scenarios were flagged in 50/50.
Flags are audit leads, not proof of misconduct — the report says so.

## Input format

Any JSON snapshot of one epoch (export it from a metagraph, a subnet
API, or generate one with `simulate`):

```json
{"subnet": "my-subnet", "netuid": 42, "epoch": 123,
 "validators": [{"uid": 0, "stake": 1200.0,
                 "weights": {"100": 0.6, "101": 0.4}}],
 "miners": [{"uid": 100}, {"uid": 101}]}
```

Weights are normalised per validator; stake is normalised across
validators. `--json` emits the full audit as JSON for pipelines, and
`--fail-on N` turns the audit into a CI gate for mechanism changes.

## Simulator

`simulate` builds a deterministic epoch (12 validators, 24 miners,
quality ~ Beta(2,5), honest validators add Gaussian scoring noise) and
injects one attack: four copiers mirroring the stake leader, a
4-validator ring boosting three low-quality miners (with per-member
jitter so it isn't byte-identical), ten identical low-stake Sybil UIDs,
or a whale holding >50% of stake. Same seed → same snapshot, so
mechanism tweaks are regression-testable.

## Design choices & limits

- **Stdlib only.** Runs anywhere Python does; no chain connection, no
  wallet, no API keys — safe to run in CI on every mechanism PR.
- **Offline by design.** It audits snapshots; fetching live metagraph
  data is deliberately left to the caller's existing tooling (the JSON
  format is the integration point).
- **One epoch at a time.** Temporal analysis (copying with a time lag,
  cluster persistence across epochs) is the natural next step.
- Risk score is a transparent weighted sum of findings, not a black
  box; every point is traceable to a named finding with evidence.

## Roadmap

1. Multi-epoch drift/lag analysis (who copies whom, with what delay).
2. `btcli`/metagraph snapshot exporter recipe + example for a live subnet.
3. Mechanism A/B mode: same miner quality, two scoring rules, compare
   attack profitability.
4. GitHub Action wrapper around `--fail-on`.

## License

MIT. Contact: GitHub Gavin-Ke · Telegram Shin Chan · Discord Gavin_202016724
