# Demo video script (≈2 minutes)

A rendered silent-caption version is in `demo/weightwatch-demo.mp4`
(regenerate: `python demo/make_demo_video.py`). For a narrated
walkthrough, screen-record the same steps:

1. **0:00 Hook** — "Subnet mechanisms get gamed in four classic ways.
   WeightWatch catches them offline, before testnet."
2. **0:15** Run `python -m weightwatch demo`. Honest epoch: risk 0.
   Weight-copying / collusion / Sybil: 64–65, HIGH RISK. Whale: 35.
3. **0:40** `python -m weightwatch simulate collusion --audit` — show
   the two critical findings: 6 near-identical pairs (cosine ≥0.980
   vs epoch median 0.873) and the 4-validator cluster [0,1,2,3].
4. **1:05** Open `reports/collusion-report.html` — risk score,
   findings, top-miner bars, metrics, similar-pairs table. Point out
   the "audit leads, not proof" caveat and baseline-adaptive
   thresholds (honest validators legitimately agree, median ≈0.9).
5. **1:35** CI gate: `python -m weightwatch analyze
   examples/collusion.json --fail-on 60` exits 2 — mechanism changes
   can be gated in CI. Zero dependencies, stdlib only.
6. **1:55 Close** — "WeightWatch: stress-test the mechanism before
   the market does." Repo link on screen.
