import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Community Cloud starts at the repository root without a src-layout install.
source = str(Path(__file__).resolve().parents[1] / "src")
if source not in sys.path:
    sys.path.insert(0, source)
from grabsupply.assistant import QUESTIONS, ZONES, answer, current

st.set_page_config(page_title="GrabSupply AI | Replay", layout="wide")
with st.sidebar:
    st.title("GrabSupply AI")
    st.caption("Independent portfolio. No Grab affiliation.")
    day = st.selectbox("December 2024", range(25, 32))
    hour = st.slider("New York hour", 0, 23, 9)
    scenario = st.selectbox(
        "Archived routing scenario", ["normal", "shock", "traffic", "biased", "scarce"]
    )
    budget = st.slider("Movement budget (CU)", 0, 6, 6)
    st.subheader("Synthetic roster")
    active = []
    consent = []
    for z, a, c in zip(ZONES, [14, 1, 2, 5], [8, 1, 1, 3], strict=True):
        left, right = st.columns(2)
        active.append(left.number_input(f"{z} active", 0, 35, a))
        consent.append(right.number_input(f"{z} willing", 0, 35, c))
    st.caption("Willing counts must be eligible and cannot exceed active counts.")
st.caption("NYC GREEN TAXI   /   HISTORICAL REPLAY   /   DECEMBER 2024")
st.title("Supply planning desk")
st.caption("Deterministic assistant. No LLM connected. No dispatch or payments.")
question = st.selectbox("Research question", list(QUESTIONS))
report = answer(
    question=question,
    slot=f"2024-12-{day}T{hour:02}:00:00",
    active=tuple(active),
    consent=tuple(consent),
    scenario=scenario,
    budget=budget * 100,
)
if not current(report):
    st.error(
        report.get("reason", "Evidence expired or inconsistent. Refresh the replay.")
    )
    st.stop()
values = {r["tool"]: r["values"] for r in report["records"]}
st.subheader(f"Dec {day} at {hour:02}:00 | Decision brief")
for r in report["records"]:
    st.write(r["finding"])
if "Forecast" in values:
    f = values["Forecast"]
    for col, z, p, gap in zip(
        st.columns(4), ZONES, f["pickups"], values["Shortage"]["gaps"], strict=True
    ):
        col.metric(
            f"Zone {z} pickups",
            f"{p:.1f}",
            f"{gap:+.1f} vs supply",
            delta_color="inverse",
            border=True,
        )
    st.caption(
        "Positive gaps indicate potential shortages. One active driver covers one request. Each hourly forecast has a separate issue time."
    )
    frame = pd.DataFrame.from_dict(
        f["trend"], orient="index", columns=[str(i) for i in ZONES]
    )
    frame.index = pd.to_datetime(frame.index)
    st.line_chart(
        frame,
        x_label="Rolling hourly forecast targets",
        y_label="Pickup proxy",
        height=270,
    )
if "Routing" in values:
    v = values["Routing"]
    st.subheader("Illustrative OR-Tools plan")
    st.caption(
        "Only the illustrative plan changes with the roster. Limits are 4 km and 24 minutes per move."
    )
    st.write("Synthetic movement cost", round(v["cost"], 2), "CU")
    st.write(v["flow"] or "No moves")
    st.dataframe(
        pd.DataFrame({"Zone": ZONES, "Before": active, "After": v["after"]}),
        hide_index=True,
    )
    st.subheader(f"Archived simulation / {scenario}")
    st.dataframe(
        pd.DataFrame(v["comparison"]).T[
            ["fulfillment_pct", "empty_km", "net_per_hour", "cost"]
        ]
    )
if "Incentives" in values:
    st.subheader("Independent incentive snapshots")
    st.dataframe(
        pd.DataFrame(values["Incentives"]["comparison"])
        .T[["added_rides", "spend", "group_gap_pp", "zone_gap_pp"]]
        .round(2)
    )
    st.caption(
        "CU is synthetic currency. Gaps are percentage points among eligible volunteers."
    )
if "Quality" in values:
    v = values["Quality"]
    st.subheader("Historical error and controlled alerts")
    st.bar_chart(pd.Series(v["mae"], name="MAE"), horizontal=True, color="#138477")
    st.write("Stress fixture alerts", v["stress"]["alerts"])
    st.dataframe(
        pd.DataFrame(
            {
                k: {a: b for a, b in v[k].items() if a != "alerts"}
                for k in ("reference", "stress")
            }
        ).round(3)
    )
if "Sequential" in values:
    st.subheader("Sequential simulation reward")
    st.bar_chart(
        pd.Series(values["Sequential"]["reward"], name="Mean reward"),
        horizontal=True,
        color="#138477",
    )
with st.expander("Sources, assumptions and tool trace"):
    st.json(report)
st.caption(
    "Generated "
    + report["generated"]
    + " | Refresh after 15 minutes. For human review only."
)
st.download_button(
    "Save evidence JSON",
    json.dumps(report, indent=2),
    "research-brief.json",
    "application/json",
)
