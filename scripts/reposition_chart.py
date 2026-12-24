"""Plot paired scenario results without modifying the experiment."""

import json
from pathlib import Path

r = json.loads(Path("reports/reposition.json").read_text())
svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="910" height="410" viewBox="0 0 910 410">',
    '<rect width="910" height="410" rx="14" fill="#102535"/>',
    '<g font-family="sans-serif" font-size="15" fill="#edf6fc">',
    '<text x="24" y="36" font-size="21">Simulated fulfillment and empty travel | ten paired seeds</text>',
]
for i, (p, color) in enumerate(
    zip(
        ["stay", "random", "shortage", "optimal"],
        ["#acbccc", "#ffbf80", "#54d8be", "#a4adff"],
        strict=True,
    )
):
    x = 167 + i * 180
    label = ["No moves", "Random", "Shortage", "OR-Tools"][i]
    svg.append(f'<text x="{x}" y="79" fill="{color}">{label}</text>')
    for j, (s, case) in enumerate(r["scenarios"].items()):
        y = 120 + 42 * j
        if i == 0:
            name = [
                "Reference",
                "Demand shock",
                "Low supply",
                "Traffic",
                "Forecast bias",
            ][j]
            svg.append(f'<text x="24" y="{y}">{name}</text>')
        v = case[p]["fulfillment_pct"]
        svg.append(
            f'<rect x="{x}" y="{y - 13}" width="{v * 1.65}" height="14" fill="{color}"/>'
        )
        svg.append(f'<text x="{x + 106}" y="{y}">{v:.1f}%</text>')
    km = r["scenarios"]["normal"][p]["empty_km"]
    svg.append(f'<text x="{x}" y="347" fill="{color}">{km:.1f} km</text>')
svg.append(
    '<text x="24" y="347">Reference travel</text><text x="24" y="388">Bars start at zero. Each row compares the same request proxy and synthetic driver draws.</text></g></svg>'
)
Path("reports/reposition.svg").write_text("".join(svg))
