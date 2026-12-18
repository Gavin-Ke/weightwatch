# WeightWatch — Short Pitch (Track 2)

## Problem
Every Bittensor subnet lives or dies by its incentive mechanism, yet
mechanism testing is mostly "deploy to testnet and watch". Weight-
copying, collusion rings, Sybil swarms and stake whales are known
attack patterns, but a designer has no quick, offline way to ask:
*does my mechanism notice, and how badly does it break?*

## Product
WeightWatch is a zero-dependency Python tool with two halves:
1. **Stress lab** — a deterministic simulator that generates honest
   epochs and injects the four classic attacks, so mechanism changes
   are regression-testable before testnet.
2. **Weight auditor** — point it at any epoch snapshot (JSON) and get
   a 0–100 risk score, named findings with evidence (copying pairs,
   collusion clusters, stake dominance, reward concentration,
   self-dealing), concentration metrics (HHI/Gini/entropy/effective
   validators), a shareable HTML report, and a CI gate (`--fail-on`).

Key insight: honest validators agree with each other (median pairwise
cosine ≈0.9), so fixed similarity thresholds flag healthy subnets.
WeightWatch thresholds adapt to each epoch's own baseline. In 50-seed
sweeps: honest 49/50 clean, copying/collusion/Sybil 50/50 caught.

## Who it's for
Subnet owners pre-launch and pre-mechanism-change; validators who want
an audit trail; researchers comparing mechanism designs. It slots into
existing workflows via JSON in/out — no wallet, no chain connection,
no API keys.

## Go-to-market
- Open-source (MIT) core; distribution through subnet-owner Discords,
  HackQuest/Bittensor builder communities, and a GitHub Action so the
  audit runs on every mechanism PR (the wedge: CI, not dashboards).
- Free for public subnets; later, hosted multi-epoch monitoring and
  alerting (temporal copying-lag analysis) as the paid tier for subnet
  teams that want continuous assurance.
- Roadmap: multi-epoch drift analysis → live metagraph exporter recipe
  → mechanism A/B attack-profitability comparison → GitHub Action.

## Why Bittensor, why now
As subnet count grows, mechanism quality becomes the differentiator —
and the failure mode is public and expensive. A shared, open audit
tool raises the floor for every subnet, which is exactly the kind of
infrastructure Track 2 exists to seed.
