# Streamlit Cloud Deployment

Use this checklist to publish the demo for client viewing.

## Repository Contents

The deployed app should include:

- `streamlit_app.py`
- `app/dashboard.py`
- `.streamlit/config.toml`
- `requirements.txt`
- `requirements-processing.txt` for local regeneration only
- `CLIENT_DEMO_README.md`
- `outputs/annotated_web.mp4`
- `outputs/heatmap.png`
- `outputs/summary.json`
- `outputs/tracks.csv`
- `outputs/events.csv`
- `outputs/zone_dwell.csv`

The raw YouTube video, local virtual environment, YOLO model, and non-browser annotated MP4 are intentionally excluded.

## Deploy On Streamlit Cloud

1. Push this folder to GitHub.
2. Open `https://share.streamlit.io`.
3. Click `New app`.
4. Select the GitHub repository.
5. Set the main file path to:

```text
streamlit_app.py
```

6. Click `Deploy`.

## Demo Positioning

This dashboard uses precomputed video analytics for a smooth client demo. In production, the processing pipeline connects to CCTV/IP camera streams and writes continuous analytics into a central database.
