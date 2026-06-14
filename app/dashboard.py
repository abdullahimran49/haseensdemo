from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


OUTPUT_DIR = Path("outputs")


@st.cache_data
def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_data
def load_csv(path: Path) -> pd.DataFrame:
    if not path.exists() or path.stat().st_size == 0:
        return pd.DataFrame()
    return pd.read_csv(path)


st.set_page_config(page_title="People Flow Analytics", layout="wide")
st.title("People Flow Analytics Dashboard")
st.caption("YOLO-based people tracking, right-door entry/exit counts, dwell analytics, density alerts, and heatmaps.")

summary_path = OUTPUT_DIR / "summary.json"
if not summary_path.exists():
    st.warning("No processed analytics found. Run `uv run python scripts/process_video.py --source data/videos/source.f136.mp4` first.")
    st.stop()

summary = load_json(summary_path)
tracks = load_csv(OUTPUT_DIR / "tracks.csv")
events = load_csv(OUTPUT_DIR / "events.csv")
dwell = load_csv(OUTPUT_DIR / "zone_dwell.csv")

metric_cols = st.columns(6)
metric_cols[0].metric("Unique People", summary["unique_people"])
metric_cols[1].metric("Entries", summary["entries"])
metric_cols[2].metric("Exits", summary["exits"])
metric_cols[3].metric("Max Density", summary["max_visible_density"])
metric_cols[4].metric("Avg Density", summary["average_visible_density"])
metric_cols[5].metric("Alert Frames", summary["density_alert_frames"])

left, right = st.columns([1.4, 1])
with left:
    st.subheader("Annotated Video")
    annotated = OUTPUT_DIR / "annotated_web.mp4"
    fallback_annotated = OUTPUT_DIR / "annotated.mp4"
    if annotated.exists():
        st.video(str(annotated))
    elif fallback_annotated.exists():
        st.video(str(fallback_annotated))
        st.caption("If this does not play, run `uv run python scripts/convert_for_web.py` to create an H.264 browser-safe copy.")
    else:
        st.info("Annotated video has not been generated yet.")

with right:
    st.subheader("Movement Heatmap")
    heatmap = OUTPUT_DIR / "heatmap.png"
    if heatmap.exists():
        st.image(str(heatmap), use_container_width=True)
    else:
        st.info("Heatmap has not been generated yet.")

if not tracks.empty:
    st.subheader("Foot Traffic Over Time")
    density = tracks.groupby("time_sec")["track_id"].nunique().reset_index(name="visible_people")
    fig = px.line(density, x="time_sec", y="visible_people", labels={"time_sec": "Time (sec)", "visible_people": "Visible people"})
    fig.add_hline(y=summary["density_alert_threshold"], line_dash="dash", annotation_text="Density alert threshold")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Movement Scatter Map")
    sampled_tracks = tracks.iloc[:: max(len(tracks) // 5000, 1)]
    fig = px.scatter(
        sampled_tracks,
        x="foot_x",
        y="foot_y",
        color="track_id",
        hover_data=["time_sec", "zones", "side"],
        labels={"foot_x": "X", "foot_y": "Y"},
        title="Tracked foot positions by person ID",
    )
    fig.update_yaxes(autorange="reversed", scaleanchor="x", scaleratio=1)
    st.plotly_chart(fig, use_container_width=True)

if not dwell.empty:
    st.subheader("Zone Dwell Time")
    zone_totals = dwell.groupby("zone", as_index=False)["dwell_seconds"].sum().sort_values("dwell_seconds", ascending=False)
    fig = px.bar(zone_totals, x="zone", y="dwell_seconds", color="zone", labels={"zone": "Zone", "dwell_seconds": "Total dwell seconds"})
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Top Individual Dwell Sessions")
    st.dataframe(dwell.sort_values("dwell_seconds", ascending=False).head(50), use_container_width=True)

st.subheader("Entry / Exit Events")
if events.empty:
    st.info("No line-crossing events detected yet. Adjust `config/zones.json` entry_line.x if needed.")
else:
    event_counts = events.groupby(["event", "time_sec"]).size().reset_index(name="count")
    st.plotly_chart(px.scatter(event_counts, x="time_sec", y="count", color="event"), use_container_width=True)
    st.dataframe(events, use_container_width=True)

with st.expander("Raw Summary"):
    st.json(summary)
