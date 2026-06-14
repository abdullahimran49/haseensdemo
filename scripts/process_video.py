from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO


PERSON_CLASS_ID = 0


@dataclass
class Zone:
    name: str
    kind: str
    points: np.ndarray


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run YOLO people-flow analytics on a video.")
    parser.add_argument("--source", default="data/videos/source.f136.mp4", help="Input video path")
    parser.add_argument("--zones", default="config/zones.json", help="Zone configuration JSON")
    parser.add_argument("--output-dir", default="outputs", help="Output directory")
    parser.add_argument("--model", default="yolo11n.pt", help="Ultralytics YOLO model")
    parser.add_argument("--confidence", type=float, default=0.25, help="Person detection confidence")
    parser.add_argument("--stride", type=int, default=1, help="Process every Nth frame")
    parser.add_argument("--density-threshold", type=int, default=8, help="Alert threshold for people visible")
    return parser.parse_args()


def load_zone_config(path: Path, width: int, height: int) -> tuple[int, list[Zone]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    entry_x = int(float(data["entry_line"]["x"]) * width)
    zones = []
    for item in data["zones"]:
        points = np.array(
            [[int(x * width), int(y * height)] for x, y in item["points"]],
            dtype=np.int32,
        )
        zones.append(Zone(item["name"], item.get("type", "zone"), points))
    return entry_x, zones


def point_in_zone(point: tuple[int, int], zone: Zone) -> bool:
    return cv2.pointPolygonTest(zone.points, point, False) >= 0


def draw_zones(frame: np.ndarray, zones: list[Zone], entry_x: int) -> None:
    palette = {
        "entry_exit": (70, 190, 255),
        "traffic": (90, 220, 90),
        "dwell": (255, 180, 80),
        "product": (220, 120, 255),
        "queue": (90, 120, 255),
    }
    overlay = frame.copy()
    for zone in zones:
        color = palette.get(zone.kind, (200, 200, 200))
        cv2.fillPoly(overlay, [zone.points], color)
        cv2.polylines(frame, [zone.points], True, color, 2)
        anchor = tuple(zone.points[0])
        cv2.putText(frame, zone.name, (anchor[0] + 6, anchor[1] + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)
    cv2.addWeighted(overlay, 0.16, frame, 0.84, 0, frame)
    cv2.line(frame, (entry_x, 0), (entry_x, frame.shape[0]), (0, 0, 255), 3)
    cv2.putText(frame, "Entry / Exit Door Line", (entry_x - 250, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    args = parse_args()
    source = Path(args.source)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    capture = cv2.VideoCapture(str(source))
    if not capture.isOpened():
        raise FileNotFoundError(f"Could not open video: {source}")

    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = capture.get(cv2.CAP_PROP_FPS) or 25
    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    entry_x, zones = load_zone_config(Path(args.zones), width, height)

    writer = cv2.VideoWriter(
        str(output_dir / "annotated.mp4"),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps / max(args.stride, 1),
        (width, height),
    )

    model = YOLO(args.model)
    heatmap = np.zeros((height, width), dtype=np.float32)
    tracks: dict[int, deque[tuple[int, int]]] = defaultdict(lambda: deque(maxlen=40))
    last_side: dict[int, str] = {}
    counted_entry: set[int] = set()
    counted_exit: set[int] = set()
    unique_people: set[int] = set()
    zone_frames: dict[tuple[int, str], int] = defaultdict(int)
    track_rows: list[dict] = []
    event_rows: list[dict] = []
    density_series: list[int] = []

    frame_index = 0
    processed_index = 0
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        frame_index += 1
        if frame_index % args.stride != 0:
            continue
        processed_index += 1
        timestamp = frame_index / fps

        results = model.track(
            frame,
            persist=True,
            classes=[PERSON_CLASS_ID],
            conf=args.confidence,
            tracker="bytetrack.yaml",
            verbose=False,
        )[0]

        visible_ids: set[int] = set()
        draw_zones(frame, zones, entry_x)

        if results.boxes is not None and results.boxes.id is not None:
            boxes = results.boxes.xyxy.cpu().numpy()
            ids = results.boxes.id.int().cpu().tolist()
            confidences = results.boxes.conf.cpu().numpy()

            for box, track_id, confidence in zip(boxes, ids, confidences):
                x1, y1, x2, y2 = [int(value) for value in box]
                foot = (int((x1 + x2) / 2), int(y2))
                center = (int((x1 + x2) / 2), int((y1 + y2) / 2))
                side = "door" if center[0] >= entry_x else "inside"

                unique_people.add(track_id)
                visible_ids.add(track_id)
                tracks[track_id].append(center)
                cv2.circle(heatmap, foot, 18, 1, -1)

                previous_side = last_side.get(track_id)
                if previous_side == "door" and side == "inside" and track_id not in counted_entry:
                    counted_entry.add(track_id)
                    event_rows.append({"time_sec": round(timestamp, 2), "frame": frame_index, "track_id": track_id, "event": "entry"})
                elif previous_side == "inside" and side == "door" and track_id not in counted_exit:
                    counted_exit.add(track_id)
                    event_rows.append({"time_sec": round(timestamp, 2), "frame": frame_index, "track_id": track_id, "event": "exit"})
                last_side[track_id] = side

                active_zones = []
                for zone in zones:
                    if point_in_zone(foot, zone):
                        zone_frames[(track_id, zone.name)] += args.stride
                        active_zones.append(zone.name)

                track_rows.append(
                    {
                        "time_sec": round(timestamp, 2),
                        "frame": frame_index,
                        "track_id": track_id,
                        "x": center[0],
                        "y": center[1],
                        "foot_x": foot[0],
                        "foot_y": foot[1],
                        "confidence": round(float(confidence), 3),
                        "side": side,
                        "zones": "|".join(active_zones),
                    }
                )

                color = (40 + track_id * 37 % 210, 220 - track_id * 29 % 170, 80 + track_id * 53 % 170)
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                cv2.putText(frame, f"ID {track_id}", (x1, max(24, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)
                for start, end in zip(list(tracks[track_id])[:-1], list(tracks[track_id])[1:]):
                    cv2.line(frame, start, end, color, 2)

        density_series.append(len(visible_ids))
        alert = len(visible_ids) >= args.density_threshold
        status_color = (0, 0, 255) if alert else (0, 180, 0)
        cv2.rectangle(frame, (12, 12), (430, 140), (20, 20, 20), -1)
        cv2.putText(frame, f"Visible density: {len(visible_ids)}", (28, 45), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)
        cv2.putText(frame, f"Unique people: {len(unique_people)}", (28, 75), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)
        cv2.putText(frame, f"Entries: {len(counted_entry)}  Exits: {len(counted_exit)}", (28, 105), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)
        cv2.putText(frame, "DENSITY ALERT" if alert else "Density normal", (28, 132), cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)
        writer.write(frame)

        if processed_index % 100 == 0:
            print(f"Processed {frame_index}/{total_frames} frames")

    capture.release()
    writer.release()

    normalized = cv2.normalize(heatmap, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    colored_heatmap = cv2.applyColorMap(normalized, cv2.COLORMAP_JET)
    cv2.imwrite(str(output_dir / "heatmap.png"), colored_heatmap)

    dwell_rows = [
        {
            "track_id": track_id,
            "zone": zone_name,
            "dwell_seconds": round(frame_count / fps, 2),
        }
        for (track_id, zone_name), frame_count in sorted(zone_frames.items())
    ]

    summary = {
        "source": str(source),
        "video_width": width,
        "video_height": height,
        "fps": fps,
        "total_frames": total_frames,
        "processed_frames": processed_index,
        "unique_people": len(unique_people),
        "entries": len(counted_entry),
        "exits": len(counted_exit),
        "max_visible_density": max(density_series, default=0),
        "average_visible_density": round(float(np.mean(density_series)) if density_series else 0, 2),
        "density_alert_threshold": args.density_threshold,
        "density_alert_frames": sum(value >= args.density_threshold for value in density_series),
        "zones": [zone.name for zone in zones],
    }

    write_csv(output_dir / "tracks.csv", track_rows, ["time_sec", "frame", "track_id", "x", "y", "foot_x", "foot_y", "confidence", "side", "zones"])
    write_csv(output_dir / "events.csv", event_rows, ["time_sec", "frame", "track_id", "event"])
    write_csv(output_dir / "zone_dwell.csv", dwell_rows, ["track_id", "zone", "dwell_seconds"])
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
