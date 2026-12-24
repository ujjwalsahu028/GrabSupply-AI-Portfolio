"""Build the README figure from the measured report."""

import json
from pathlib import Path

r = json.loads(Path("reports/results.json").read_text())
svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="315" viewBox="0 0 800 315">',
    '<rect width="800" height="315" rx="12" fill="#102535"/>',
    '<g font-family="sans-serif" fill="#edf6fc" font-size="15">',
    '<text x="28" y="34" font-size="20">Mean absolute error | pickups per zone-hour</text>',
]
for i, split in enumerate(("validation", "test")):
    y = 67 + i * 35
    svg.append(f'<text x="28" y="{y}">{split.title()}</text>')
    for j, (lag, color) in enumerate([("24", "#ffbf80"), ("168", "#54d8be")]):
        x = 135 + 320 * j
        v = r[split][lag]["mae"]
        svg.append(
            f'<rect x="{x}" y="{y - 15}" width="{v * 50}" height="18" fill="{color}"/>'
        )
        svg.append(f'<text x="{x + 196}" y="{y}">{lag}h   {v:.2f}</text>')
svg.append(
    '<text x="28" y="161" font-size="20">January pickups by local hour | four zones combined</text>'
)
for hour, count in enumerate(r["hourly"]):
    h = count / 25
    x = 30 + hour * 31
    svg.append(
        f'<rect x="{x}" y="{274 - h}" width="23" height="{h}" fill="#54d8be"><title>{hour}h / {count}</title></rect>'
    )
    svg.append(f'<text x="{x}" y="297">{hour:02}</text>')
    if count == max(r["hourly"]):
        svg.append(f'<text x="{x - 5}" y="{269 - h}">{count}</text>')
Path("reports/profile.svg").write_text("".join(svg) + "</g></svg>")
