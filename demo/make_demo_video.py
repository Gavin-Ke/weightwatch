"""Render demo/weightwatch-demo.mp4: captioned slides with real output.

Uses Pillow + ffmpeg if available. Silent by design (captions burned
in) so it can be uploaded as-is or re-narrated.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from weightwatch import audit, simulate  # noqa: E402

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

W, H = 1280, 720
BG, FG, ACCENT, MUTED = (13, 17, 23), (230, 237, 243), (88, 166, 255), (139, 148, 158)


def font(size, bold=False):
    names = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
             else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
             "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf" if bold
             else "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"]
    for n in names:
        if Path(n).exists():
            return ImageFont.truetype(n, size)
    return ImageFont.load_default()


def slide(title, lines, accent=ACCENT):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 10], fill=accent)
    d.text((70, 60), title, font=font(52, bold=True), fill=FG)
    y = 170
    for line, size, color in lines:
        d.text((70, y), line, font=font(size), fill=color)
        y += size + 26
    d.text((70, H - 60), "WeightWatch · Track 2 · 2026 Bittensor Global Hackathon",
           font=font(24), fill=MUTED)
    return img


def main():
    demo_lines = []
    for name in ("honest", "weight-copying", "collusion", "sybil", "whale"):
        r = audit(simulate(name))
        demo_lines.append((f"{name:<16} risk {r.risk_score:>3.0f}/100   {r.verdict}",
                           40, FG))
    coll = audit(simulate("collusion"))
    slides = [
        (slide("WeightWatch", [
            ("Bittensor incentive stress lab & weight auditor", 36, ACCENT),
            ("", 20, FG),
            ("Subnet mechanisms get gamed in four classic ways:", 34, FG),
            ("weight-copying · collusion · Sybil swarms · stake whales", 34, FG),
            ("Catch them offline — before testnet.", 34, FG)]), 5),
        (slide("$ python -m weightwatch demo", demo_lines), 6),
        (slide("Collusion audit", [
            (f"risk {coll.risk_score:.0f}/100 — {coll.verdict}", 44, (255, 123, 114)),
            ("6 validator pairs near-identical (cosine >= 0.980", 34, FG),
            ("  vs epoch median 0.873)", 34, FG),
            ("4-validator high-similarity cluster: [0, 1, 2, 3]", 34, FG),
            ("Honest validators agree too (median ~0.9) — so", 34, MUTED),
            ("thresholds adapt to each epoch's own baseline.", 34, MUTED)]), 7),
        (slide("Built for developer workflow", [
            ("Zero dependencies · Python stdlib only", 36, FG),
            ("JSON in / JSON out · self-contained HTML report", 36, FG),
            ("CI gate:  analyze snapshot.json --fail-on 60", 36, FG),
            ("  exits 2 when risk is too high", 36, MUTED),
            ("50-seed sweep: honest 49/50 clean,", 36, FG),
            ("copying / collusion / Sybil 50/50 caught", 36, FG)]), 7),
        (slide("WeightWatch", [
            ("Stress-test the mechanism before the market does.", 38, ACCENT),
            ("", 20, FG),
            ("github.com/Gavin-Ke/weightwatch", 34, FG),
            ("MIT licensed · Track 2: Tools & Infrastructure", 30, MUTED)]), 5),
    ]
    out = Path(__file__).parent / "weightwatch-demo.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        listing = []
        for i, (img, secs) in enumerate(slides):
            p = Path(tmp) / f"slide{i}.png"
            img.save(p)
            listing.append(f"file '{p}'\nduration {secs}")
        listing.append(f"file '{Path(tmp) / f'slide{len(slides)-1}.png'}'")
        concat = Path(tmp) / "list.txt"
        concat.write_text("\n".join(listing))
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
             "-vf", "fps=30,format=yuv420p", "-c:v", "libx264",
             "-movflags", "+faststart", str(out)],
            check=True, capture_output=True)
    print(f"wrote {out} ({out.stat().st_size/1024:.0f} KiB)")


if __name__ == "__main__":
    main()
