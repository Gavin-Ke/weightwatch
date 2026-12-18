"""WeightWatch CLI.

  python -m weightwatch demo
  python -m weightwatch simulate collusion --out examples/collusion.json
  python -m weightwatch analyze examples/collusion.json \
      --html reports/collusion.html --json reports/collusion.json \
      --fail-on 60          # exit 2 when risk >= 60 (CI gate)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import audit
from .report import render_html
from .simulate import SCENARIOS, simulate


def _print(result) -> None:
    d = result.to_dict()
    print(f"subnet={d['subnet']} epoch={d['epoch']} "
          f"risk={d['risk_score']:.0f}/100 verdict={d['verdict']}")
    for f in d["findings"]:
        print(f"  [{f['severity'].upper()}] {f['code']}: {f['message']}")
    m = d["metrics"]
    print(f"  effective_validators={m['effective_validators']} "
          f"top1_miner={m['top1_miner_share']:.1%} "
          f"top5_miners={m['top5_miner_share']:.1%} "
          f"copy_pairs={m['copy_pairs_ge_threshold']} "
          f"largest_cluster={m['largest_similarity_cluster']}")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="weightwatch", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("analyze", help="audit a snapshot JSON file")
    a.add_argument("snapshot")
    a.add_argument("--html")
    a.add_argument("--json", dest="json_out")
    a.add_argument("--fail-on", type=float, default=None,
                   help="exit 2 if risk score >= this value")

    s = sub.add_parser("simulate", help="generate an adversarial snapshot")
    s.add_argument("scenario", choices=SCENARIOS)
    s.add_argument("--seed", type=int, default=7)
    s.add_argument("--out")
    s.add_argument("--audit", action="store_true",
                   help="audit the generated snapshot immediately")

    sub.add_parser("demo", help="audit every scenario and print a table")

    args = p.parse_args(argv)

    if args.cmd == "demo":
        print(f"{'scenario':<18} {'risk':>5}  verdict")
        for name in SCENARIOS:
            r = audit(simulate(name))
            print(f"{name:<18} {r.risk_score:>5.0f}  {r.verdict}")
            for f in r.findings:
                if f.severity != "info":
                    print(f"{'':<18}        {f.code}")
        return 0

    if args.cmd == "simulate":
        snap = simulate(args.scenario, seed=args.seed)
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(json.dumps(snap, indent=2))
            print(f"wrote {args.out}")
        if args.audit or not args.out:
            _print(audit(snap))
        return 0

    snap = json.loads(Path(args.snapshot).read_text())
    result = audit(snap)
    _print(result)
    if args.html:
        Path(args.html).parent.mkdir(parents=True, exist_ok=True)
        Path(args.html).write_text(render_html(result))
        print(f"wrote {args.html}")
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(json.dumps(result.to_dict(), indent=2))
        print(f"wrote {args.json_out}")
    if args.fail_on is not None and result.risk_score >= args.fail_on:
        print(f"CI gate: risk {result.risk_score:.0f} >= {args.fail_on:.0f}",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
