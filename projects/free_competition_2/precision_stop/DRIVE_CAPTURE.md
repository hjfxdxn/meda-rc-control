**English** · [简体中文](DRIVE_CAPTURE_ZH.md)

# Supervised low-speed photo collection

Use the separate car83_capture sketch with capture_drive.py and capture_distance.py. It requires cap2/ccap2. Neither cap1 nor the race controller is interchangeable. This revision was not physically verified in the original record. It cannot stop precisely at the finish.

Disconnect motor power for upload. D5 starts at 1822 µs with a 20 ms period. Parked trim spans 1700–1900 µs. Visual correction is limited to ±80 µs and final output to 1150–1950 µs. D6 uses 1515 µs at 10 ms, forward offset +100 to +150 µs only. Wait at least three seconds at neutral and send STOP before RUN. A 350 ms command gap latches neutral. Do not drive after initialization or PWM errors.

## Parked calibration

```bash
cd /home/mech/free-competition2-20261204/precision_stop
PYTHONNOUSERSITE=1 /home/mech/miniconda3/envs/car83-yolo26/bin/python capture_distance.py \
  --camera 0 --serial /dev/ttyACM0 --calibrate-steering
```

Check the port, use J/L for −5/+5 µs and observe actual direction. When straight and READY matches the request, press K to save steering_trim.json. Start is disabled during calibration.

## Drive capture

Raise the wheels and verify stop at 1515 and forward at 1615 µs before a supervised trial. Use local private weights.

```bash
cd /home/mech/free-competition2-20261204/precision_stop
PYTHONNOUSERSITE=1 /home/mech/miniconda3/envs/car83-yolo26/bin/python capture_distance.py \
  --camera 0 --interval 1 \
  --serial /dev/ttyACM0 \
  --slow-offset 100 \
  --weights runs_real/pillar_real_v1/weights/best.pt
```

Start requires fresh READY and consecutive complete pillar pairs. Missing, ambiguous or clipped pillars cancel forward. Pause or Space requests neutral. After physical standstill press T, enter the front gap in metres and press Enter. Resume explicitly. New run does not start motion. Q exits. There is no per-run duration cap. Keep a way to cut power.

The host sends every 50 ms. A 250 ms image stall or 500 ms stale report stops requests. Recovery never resumes automatically. Omit --serial for manual capture. Label raw frames separately and split complete sessions, keeping adjacent frames together. Store captures locally.
