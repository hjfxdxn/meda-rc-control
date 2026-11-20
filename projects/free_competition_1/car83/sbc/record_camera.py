"""Record raw camera video and unlabelled training frames without vehicle control."""
import argparse
import json
import signal
import sys
import time
from pathlib import Path

import cv2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seconds", type=float, default=180)
    args = parser.parse_args()
    if not 1 <= args.seconds <= 600:
        parser.error("Duration must be between 1 and 600 seconds")
    args.output.mkdir(parents=True, exist_ok=False)
    frames_dir = args.output / "frames"
    frames_dir.mkdir()
    stop = False

    def request_stop(*_):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    backend = cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_V4L2
    camera = cv2.VideoCapture(args.camera, backend)
    camera.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    camera.set(cv2.CAP_PROP_FPS, 15)
    writer = None
    count = saved = 0
    start = time.monotonic()
    next_sample = next_status = 0.0
    state, error = "initializing", None

    def status():
        data = {"state": state, "video_frames": count, "saved_images": saved,
                "elapsed_seconds": round(time.monotonic()-start, 2),
                "error": error, "labels": "unlabelled", "serial_opened": False}
        temp = args.output / "status.tmp"
        temp.write_text(json.dumps(data, indent=2))
        temp.replace(args.output / "status.json")

    try:
        if not camera.isOpened():
            raise RuntimeError("Could not open camera")
        for _ in range(15):
            ok, frame = camera.read()
            if not ok:
                raise RuntimeError("Camera warm-up failed")
        height, width = frame.shape[:2]
        writer = cv2.VideoWriter(str(args.output / "camera.avi"),
                                 cv2.VideoWriter_fourcc(*"MJPG"), 15, (width, height))
        if not writer.isOpened():
            raise RuntimeError("Could not create video writer")
        start = time.monotonic()
        with (args.output / "timestamps.csv").open("w") as timestamps:
            timestamps.write("video_frame,elapsed_seconds,snapshot\n")
            while not stop:
                ok, frame = camera.read()
                now = time.monotonic()-start
                if not ok:
                    raise RuntimeError("Camera stopped returning frames")
                if now >= args.seconds:
                    break
                writer.write(frame)
                name = ""
                if now >= next_sample:
                    name = f"frame_{saved:06d}.jpg"
                    if not cv2.imwrite(str(frames_dir/name), frame, [cv2.IMWRITE_JPEG_QUALITY, 95]):
                        raise RuntimeError("Could not save training frame")
                    saved += 1
                    next_sample = now + .5
                timestamps.write(f"{count},{now:.6f},{name}\n")
                count += 1
                state = "recording"
                if now >= next_status:
                    timestamps.flush()
                    status()
                    next_status = now + 1
        state = "complete"
    except Exception as exc:
        state, error = "failed", str(exc)
        raise
    finally:
        camera.release()
        if writer is not None:
            writer.release()
        status()


if __name__ == "__main__":
    main()
