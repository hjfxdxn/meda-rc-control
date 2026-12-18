**English** · [简体中文](CAPTURE_GUIDE_ZH.md)

# Manual capture and measured distances

This tool opens the camera only. Pause does not stop the vehicle. Turn off motor power, close other camera clients and use the Jetson graphical desktop. Omit --weights for images without detection.

```bash
cd /home/mech/free-competition2-20261204/precision_stop
PYTHONNOUSERSITE=1 /home/mech/miniconda3/envs/car83-yolo26/bin/python capture_distance.py \
  --camera 0 --interval 1 \
  --weights runs/detect/runs/pillar_bootstrap_24/weights/best.pt
```

1. Point at the finish and press Space or Start / Resume. Push the car manually. The example saves one frame per second.
2. Stop physically before Pause. Press T to retake if needed. Measure from the foremost point to the stopping line in metres. Enter the number and press Enter or Save distance.
3. Save before resuming or creating a new run. R creates a run without overwriting earlier images. Q exits. Unmeasured frames retain an unknown distance.

## Files

The terminal prints CAPTURE_DIRECTORY. A unique session ID and elapsed monotonic time avoid reliance on the device clock.

```text
captures/session_<unique_id>/
  run_001_frame_000001_raw.jpg
  run_001_frame_000001_preview.jpg
  frames.jsonl
  distances.jsonl
  events.jsonl
  config_snapshot.json
```

Use raw images for annotation. Preview images show optional detections. frames.jsonl records image metadata, distances.jsonl binds measurements to individual frames and events.jsonl records run changes. Distance labels are separate from YOLO boxes. Keep all files private. Sample 10, 7, 5, 3, 2 and 1 m where practical. Retain examples with clipped or missing pillars.
