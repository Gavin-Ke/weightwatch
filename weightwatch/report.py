"""Self-contained HTML audit report (no external assets)."""
from __future__ import annotations

import html

_COLORS = {"HEALTHY": "#1a9850", "WATCH": "#b58900",
           "ELEVATED": "#e8590c", "HIGH RISK": "#d6336c"}


def render_html(result) -> str:
    d = result.to_dict()
    color = _COLORS.get(d["verdict"], "#555")
    bars = "".join(
        f'<div class="row"><span>miner {html.escape(str(m["miner"]))}</span>'
        f'<div class="bar"><i style="width:{m["score_share"]*100:.1f}%"></i></div>'
        f'<b>{m["score_share"]:.1%}</b></div>'
        for m in d["miner_ranking"][:10])
    findings = "".join(
        f'<li class="{f["severity"]}"><b>{f["code"]}</b> — '
        f'{html.escape(f["message"])}</li>' for f in d["findings"])
    metrics = "".join(
        f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(v))}</td></tr>"
        for k, v in d["metrics"].items())
    pairs = "".join(
        f'<tr><td>{p["a"]}</td><td>{p["b"]}</td><td>{p["cosine"]:.4f}</td>'
        f'<td>{p["combined_stake_share"]:.1%}</td></tr>'
        for p in d["similar_pairs"][:15]) or \
        '<tr><td colspan="4">none at cosine &ge; 0.90</td></tr>'
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>WeightWatch audit — {html.escape(str(d['subnet']))}</title>
<style>
body{{font-family:system-ui,sans-serif;margin:2rem auto;max-width:880px;
padding:0 1rem;color:#1c1e21;background:#fafafa}}
.card{{background:#fff;border:1px solid #e3e3e3;border-radius:12px;
padding:1.2rem 1.4rem;margin:1rem 0}}
.score{{font-size:3rem;font-weight:800;color:{color}}}
.row{{display:flex;align-items:center;gap:.6rem;margin:.3rem 0}}
.row span{{width:90px}} .row b{{width:60px;text-align:right}}
.bar{{flex:1;background:#eee;border-radius:6px;height:14px}}
.bar i{{display:block;height:100%;background:{color};border-radius:6px}}
table{{border-collapse:collapse;width:100%}}
td,th{{border-bottom:1px solid #eee;padding:.35rem .5rem;text-align:left}}
li.critical{{color:#a61e4d}} li.warn{{color:#b35c00}}
small{{color:#666}}
</style></head><body>
<h1>WeightWatch incentive audit</h1>
<p>Subnet <b>{html.escape(str(d['subnet']))}</b> · netuid {d['netuid']} ·
epoch {d['epoch']}</p>
<div class="card"><div class="score">{d['risk_score']:.0f}/100</div>
<b style="color:{color}">{d['verdict']}</b>
<ul>{findings}</ul>
<small>Flags are audit leads, not proof of misconduct. Honest validators
scoring the same miners can legitimately look similar; confirm with
stake history and timing before acting.</small></div>
<div class="card"><h2>Top miners by stake-weighted score</h2>{bars}</div>
<div class="card"><h2>Metrics</h2><table>{metrics}</table></div>
<div class="card"><h2>Most similar validator pairs</h2>
<table><tr><th>UID A</th><th>UID B</th><th>cosine</th>
<th>combined stake</th></tr>{pairs}</table></div>
</body></html>"""
