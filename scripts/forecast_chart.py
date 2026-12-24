"""Render fold and holdout errors from measured reports."""

import json
from pathlib import Path

cv = json.loads(Path("reports/selection.json").read_text())
result = json.loads(Path("reports/forecast.json").read_text())
assert cv["manifest"] == result["manifest"]
svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="880" height="355" viewBox="0 0 880 355">',
    '<rect width="880" height="355" rx="14" fill="#11273a"/>',
    '<g font-family="sans-serif" font-size="16" fill="white">',
    '<text x="26" y="36" font-size="22">Hourly pickup forecasts | MAE by evaluation month</text>',
    '<text x="26" y="63" fill="#b3cbd8">Pickups per zone-hour, lower is better. Teal marks the validation choice.</text>',
]
labels = ["Daily", "Weekly", "Four-week mean", "Boosting", "PyTorch"]
for j, (label, metrics) in enumerate(
    zip(
        ["July", "September", "October", "December test"],
        [*cv["folds"].values(), result["test"]],
        strict=True,
    )
):
    x = 185 + 170 * j
    svg.append(f'<text x="{x}" y="106">{label}</text>')
    for i, (k, name) in enumerate(zip(cv["mean_mae"], labels, strict=True)):
        y = 146 + i * 43
        if j == 0:
            svg.append(f'<text x="26" y="{y}">{name}</text>')
        mae = metrics[k]["mae"]
        color = "#54d8be" if k == cv["selected"] else "#96afc6"
        svg.append(
            f'<rect x="{x}" y="{y - 14}" width="{mae * 25}" height="16" rx="3" fill="{color}"/>'
        )
        svg.append(f'<text x="{x + 110}" y="{y}">{mae:.2f}</text>')
Path("reports/forecast.svg").write_text("".join(svg) + "</g></svg>")
