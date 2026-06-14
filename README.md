# People Flow Analytics Demo

Local client demo for people counting, entry/exit analytics, zone dwell time, heatmaps, queue monitoring, and dashboard review.

For a non-technical client walkthrough, read `CLIENT_DEMO_README.md`.

For Streamlit Cloud deployment, read `DEPLOYMENT.md`.

## Quick Start

```powershell
uv venv --python 3.11 .venv
uv pip install -r requirements-processing.txt
uv run python scripts/process_video.py --source data/videos/source.f136.mp4
uv run python scripts/convert_for_web.py
uv run streamlit run app/dashboard.py
```

The downloaded YouTube video is in `data/videos/source.f136.mp4`.

## What It Produces

- `outputs/annotated.mp4` — processed video with person IDs, trails, zones, and entry/exit line.
- `outputs/annotated_web.mp4` — browser-friendly H.264 version for the dashboard.
- `outputs/summary.json` — headline metrics for dashboard cards.
- `outputs/tracks.csv` — frame-by-frame tracked person positions.
- `outputs/events.csv` — entry/exit crossing events.
- `outputs/zone_dwell.csv` — dwell time by tracked ID and zone.
- `outputs/heatmap.png` — movement density heatmap.

## Notes

- The right-side door is represented by a vertical entry/exit line near the right edge.
- Entering is counted when a tracked person crosses from the door side into the store.
- Exiting is counted when a tracked person crosses from inside toward the right-side door.
- Unique counting is based on YOLO tracking IDs within the processed video. For production CCTV, add a ReID model for cross-camera or long-gap identity recovery.
