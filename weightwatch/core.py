"""Core incentive-mechanism audit logic for WeightWatch.

Pure standard library. Input is a plain dict (from JSON) describing one
epoch of a Bittensor-style subnet:

{
  "subnet": "example", "netuid": 1, "epoch": 123,
  "validators": [{"uid": 0, "stake": 1200.0,
                  "weights": {"10": 0.6, "11": 0.4}}],
  "miners": [{"uid": 10}, {"uid": 11}]
}

Weights are normalised per validator. Stake is normalised across
validators. Nothing here talks to a chain: the same audit runs on
exported metagraph snapshots, simulator output, or unit-test fixtures,
which is what makes it usable in CI before a mechanism change ships.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field


def _norm(weights: dict) -> dict:
    clean = {str(k): max(0.0, float(v)) for k, v in weights.items()}
    total = sum(clean.values())
    if total <= 0:
        return {k: 0.0 for k in clean}
    return {k: v / total for k, v in clean.items()}


def cosine(a: dict, b: dict) -> float:
    keys = set(a) | set(b)
    dot = sum(a.get(k, 0.0) * b.get(k, 0.0) for k in keys)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def hhi(shares) -> float:
    """Herfindahl-Hirschman index of a share distribution (0..1)."""
    return sum(s * s for s in shares)


def gini(values) -> float:
    vals = sorted(v for v in values if v >= 0)
    n = len(vals)
    if n == 0 or sum(vals) == 0:
        return 0.0
    cum = sum((i + 1) * v for i, v in enumerate(vals))
    return (2 * cum) / (n * sum(vals)) - (n + 1) / n


def entropy(shares) -> float:
    return -sum(s * math.log2(s) for s in shares if s > 0)


@dataclass
class Finding:
    severity: str  # info | warn | critical
    code: str
    message: str
    evidence: dict = field(default_factory=dict)


@dataclass
class AuditResult:
    subnet: str
    netuid: object
    epoch: object
    risk_score: float
    verdict: str
    metrics: dict
    miner_ranking: list
    similar_pairs: list
    clusters: list
    findings: list

    def to_dict(self) -> dict:
        return {
            "subnet": self.subnet, "netuid": self.netuid, "epoch": self.epoch,
            "risk_score": round(self.risk_score, 1), "verdict": self.verdict,
            "metrics": self.metrics, "miner_ranking": self.miner_ranking,
            "similar_pairs": self.similar_pairs, "clusters": self.clusters,
            "findings": [vars(f) for f in self.findings],
        }


def _clusters(uids, pairs, threshold):
    parent = {u: u for u in uids}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for p in pairs:
        if p["cosine"] >= threshold:
            ra, rb = find(p["a"]), find(p["b"])
            if ra != rb:
                parent[ra] = rb
    groups = {}
    for u in uids:
        groups.setdefault(find(u), []).append(u)
    return sorted((sorted(g) for g in groups.values() if len(g) > 1),
                  key=len, reverse=True)


def audit(snapshot: dict, copy_threshold: float = 0.98,
          cluster_threshold: float = 0.97) -> AuditResult:
    validators = snapshot.get("validators", [])
    if not validators:
        raise ValueError("snapshot has no validators")
    stakes = [max(0.0, float(v.get("stake", 0))) for v in validators]
    total_stake = sum(stakes)
    if total_stake <= 0:
        raise ValueError("total validator stake must be positive")
    stake_share = [s / total_stake for s in stakes]
    weight_vecs = [_norm(v.get("weights", {})) for v in validators]
    uids = [v.get("uid", i) for i, v in enumerate(validators)]

    # Stake-weighted aggregate miner scores (the incentive outcome).
    miner_score = {}
    for share, vec in zip(stake_share, weight_vecs):
        for miner, w in vec.items():
            miner_score[miner] = miner_score.get(miner, 0.0) + share * w
    ranking = sorted(miner_score.items(), key=lambda kv: -kv[1])
    miner_shares = [s for _, s in ranking]

    # Pairwise validator similarity: weight-copying / collusion signal.
    # Honest validators scoring the same miners are *expected* to agree
    # (median cosine ~0.9 in simulation), so thresholds adapt to the
    # epoch baseline: only similarity well above the median counts.
    all_cos = []
    raw_pairs = []
    for i in range(len(validators)):
        for j in range(i + 1, len(validators)):
            c = cosine(weight_vecs[i], weight_vecs[j])
            all_cos.append(c)
            raw_pairs.append((uids[i], uids[j], c,
                              stake_share[i] + stake_share[j]))
    ordered = sorted(all_cos)
    median_cos = ordered[len(ordered) // 2] if ordered else 0.0
    eff_copy = min(0.995, max(copy_threshold, median_cos + 0.04))
    eff_cluster = min(0.99, max(cluster_threshold, median_cos + 0.03))
    pairs = [{"a": a, "b": b, "cosine": round(c, 4),
              "combined_stake_share": round(s, 4)}
             for a, b, c, s in raw_pairs if c >= 0.90]
    pairs.sort(key=lambda p: -p["cosine"])
    clusters = _clusters(uids, pairs, eff_cluster)

    # Self-dealing: a validator weighting its own miner UID.
    self_dealing = []
    for uid, share, vec in zip(uids, stake_share, weight_vecs):
        own = vec.get(str(uid), 0.0)
        if own > 0:
            self_dealing.append({"uid": uid, "own_weight": round(own, 4),
                                 "stake_share": round(share, 4)})

    metrics = {
        "validators": len(validators),
        "miners_scored": len(miner_score),
        "stake_hhi": round(hhi(stake_share), 4),
        "effective_validators": round(1 / hhi(stake_share), 2),
        "top_validator_stake_share": round(max(stake_share), 4),
        "miner_hhi": round(hhi(miner_shares), 4),
        "miner_gini": round(gini(miner_shares), 4),
        "miner_entropy_bits": round(entropy(miner_shares), 3),
        "top1_miner_share": round(miner_shares[0], 4) if miner_shares else 0,
        "top5_miner_share": round(sum(miner_shares[:5]), 4),
        "median_pair_cosine": round(median_cos, 4),
        "effective_copy_threshold": round(eff_copy, 4),
        "similar_pairs_ge_0.90": len(pairs),
        "copy_pairs_ge_threshold": sum(
            1 for p in pairs if p["cosine"] >= eff_copy),
        "largest_similarity_cluster": len(clusters[0]) if clusters else 0,
        "self_dealing_validators": len(self_dealing),
    }

    findings, risk = [], 0.0
    copies = [p for p in pairs if p["cosine"] >= eff_copy]
    if copies:
        risk += min(40, 12 + 6 * len(copies))
        findings.append(Finding(
            "critical", "WEIGHT_COPYING",
            f"{len(copies)} validator pair(s) have near-identical weight "
            f"vectors (cosine >= {eff_copy:.3f}, epoch median "
            f"{median_cos:.3f}); classic weight-copying "
            "or a single operator behind several UIDs.",
            {"pairs": copies[:5]}))
    if clusters and len(clusters[0]) >= 3:
        risk += min(25, 6 * len(clusters[0]))
        findings.append(Finding(
            "critical", "COLLUSION_CLUSTER",
            f"{len(clusters[0])} validators form a high-similarity cluster "
            f"(cosine >= {eff_cluster:.3f} vs epoch median "
            f"{median_cos:.3f}): {clusters[0]}. Independent "
            "validators rarely agree this precisely by chance.",
            {"clusters": clusters}))
    if metrics["top_validator_stake_share"] >= 0.34:
        risk += 35 if metrics["top_validator_stake_share"] >= 0.5 else 25
        findings.append(Finding(
            "critical", "STAKE_DOMINANCE",
            f"One validator holds {metrics['top_validator_stake_share']:.0%} "
            "of stake; it can unilaterally swing miner incentives.",
            {}))
    elif metrics["effective_validators"] < 5:
        risk += 10
        findings.append(Finding(
            "warn", "LOW_EFFECTIVE_VALIDATORS",
            f"Only {metrics['effective_validators']} effective validators "
            "(1/HHI of stake); consensus is thinner than the UID count "
            "suggests.", {}))
    if metrics["top5_miner_share"] >= 0.90 and metrics["miners_scored"] >= 10:
        risk += 12
        findings.append(Finding(
            "warn", "REWARD_CONCENTRATION",
            f"Top 5 miners capture {metrics['top5_miner_share']:.0%} of "
            "weighted score across "
            f"{metrics['miners_scored']} scored miners; check whether the "
            "mechanism still rewards marginal quality.", {}))
    heavy_self = [s for s in self_dealing if s["own_weight"] >= 0.5]
    if heavy_self:
        risk += min(15, 5 * len(heavy_self))
        findings.append(Finding(
            "warn", "SELF_DEALING",
            f"{len(heavy_self)} validator(s) put >=50% of their weight on "
            "their own miner UID.", {"validators": heavy_self}))
    if not findings:
        findings.append(Finding(
            "info", "NO_MAJOR_ANOMALY",
            "No copying, collusion cluster, stake dominance, or extreme "
            "reward concentration detected in this snapshot. Similarity "
            "alone is not proof of misconduct; treat flags as audit leads.",
            {}))

    risk = min(100.0, risk)
    verdict = ("HIGH RISK" if risk >= 60 else
               "ELEVATED" if risk >= 30 else
               "WATCH" if risk >= 12 else "HEALTHY")
    return AuditResult(
        subnet=snapshot.get("subnet", "unknown"),
        netuid=snapshot.get("netuid"), epoch=snapshot.get("epoch"),
        risk_score=risk, verdict=verdict, metrics=metrics,
        miner_ranking=[{"miner": m, "score_share": round(s, 4)}
                       for m, s in ranking],
        similar_pairs=pairs, clusters=clusters, findings=findings)
