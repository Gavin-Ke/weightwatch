"""Deterministic subnet simulator with adversarial scenarios.

Lets a subnet designer stress-test an incentive mechanism *before*
testnet: generate honest epochs, then inject weight-copying, a
collusion ring, a Sybil swarm, or a stake whale, and check that the
audit (and the mechanism) reacts the way the design intends.
"""
from __future__ import annotations

import random

SCENARIOS = ("honest", "weight-copying", "collusion", "sybil", "whale")


def _scores(rng, quality, noise):
    raw = {}
    for uid, q in quality.items():
        raw[str(uid)] = max(0.0, q + rng.gauss(0, noise)) ** 2
    total = sum(raw.values()) or 1.0
    return {k: v / total for k, v in raw.items()}


def simulate(scenario: str = "honest", seed: int = 7,
             n_validators: int = 12, n_miners: int = 24) -> dict:
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario {scenario!r}; choose {SCENARIOS}")
    rng = random.Random(seed)
    miner_uids = list(range(100, 100 + n_miners))
    quality = {u: rng.betavariate(2, 5) for u in miner_uids}
    validators = []
    for i in range(n_validators):
        validators.append({
            "uid": i,
            "stake": round(rng.lognormvariate(7, 0.6), 2),
            "weights": _scores(rng, quality, noise=0.08),
        })

    if scenario == "weight-copying":
        leader = max(validators, key=lambda v: v["stake"])
        for v in validators[1:5]:  # four lazy copiers mirror the leader
            v["weights"] = dict(leader["weights"])
    elif scenario == "collusion":
        ring_miners = miner_uids[-3:]  # low-quality miners the ring boosts
        for v in validators[:4]:
            boosted = {str(u): 0.02 for u in miner_uids}
            for u in ring_miners:
                boosted[str(u)] = 0.30
            # small per-member jitter so the ring is not byte-identical
            boosted = {k: max(0.0, val + rng.gauss(0, 0.004))
                       for k, val in boosted.items()}
            total = sum(boosted.values())
            v["weights"] = {k: val / total for k, val in boosted.items()}
    elif scenario == "sybil":
        base = _scores(rng, quality, noise=0.01)
        for k in range(10):  # one operator, ten low-stake identical UIDs
            validators.append({"uid": 50 + k, "stake": 40.0,
                               "weights": dict(base)})
    elif scenario == "whale":
        validators[0]["stake"] = sum(v["stake"] for v in validators) * 1.2

    return {"subnet": f"simulated-{scenario}", "netuid": None,
            "epoch": seed, "scenario": scenario,
            "validators": validators,
            "miners": [{"uid": u} for u in miner_uids]}
