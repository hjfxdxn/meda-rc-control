# Free competition 1 — Car 83 Jetson vision and UNO control

This directory packages the November 13 control program and November 20 YOLO26n sign-detection updates. Read the [current rule adaptation record](docs/RULES_UPDATE_ZH.md) before preparing for the driving-school competition.

| Component | Entry point |
|---|---|
| UNO R4 WiFi firmware | [meda_car.ino](firmware/meda_car/meda_car.ino) |
| Vehicle pulse configuration | [VisionBenchConfig.h](firmware/meda_car/VisionBenchConfig.h) |
| Jetson camera and controls | [camera_preview.py](sbc/camera_preview.py) |
| Line and arrow recognition | [track_vision.py](sbc/track_vision.py) |
| Optional YOLO course-sign detector | [yolo_signs.py](sbc/yolo_signs.py) |
| Completed Jetson synthetic training | [Training record](docs/YOLO_TRAINING_20261120.md) |
| Camera replay adaptation | [12-epoch training record](docs/SCREEN_REPLAY_TRAINING_20261120.md) |
| Latest model and power-loss recovery | [24-epoch focused continuation](docs/FOCUS24_TRAINING_20261120.md) |
| Downloadable latest checkpoint | [Model and usage](models/README.md) |
| YOLO26n training and deployment | [YOLO_SETUP.md](docs/YOLO_SETUP.md) |
| Remembered direction and race state | [race_state.py](sbc/race_state.py) |
| USB serial protocol | [vision_serial.py](sbc/vision_serial.py) |
| Visual replay checks | [check_race.py](sbc/check_race.py) |
| Browser course simulator | [track-simulator.html](sbc/trainning/track-simulator.html) |
| Confirmed map and original sign camera simulator | [map-camera.html](sbc/trainning/map-camera.html) |
| Map simulation and dataset notes | [MAP_SIMULATOR.md](docs/MAP_SIMULATOR.md) |
| Chinese commissioning manual | [CAR83_RACE_ACCEPTANCE_ZH.md](docs/CAR83_RACE_ACCEPTANCE_ZH.md) |
| English commissioning manual | [CAR83_RACE_ACCEPTANCE.md](docs/CAR83_RACE_ACCEPTANCE.md) |

## Running the existing program

For a camera-only preview using the included latest model, run from this project directory in the private Jetson environment:

```sh
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python sbc/camera_preview.py \
  --live --camera 0 --output snapshots \
  --yolo-model models/screen_yolo26n_v2_focus24.pt --yolo-device 0 --yolo-conf 0.5
```

This command does not open a vehicle serial port. On the reused 21-image camera-replay benchmark, the latest model detects 19/20 signs at confidence 0.5, including 6/6 right arrows and 5/5 slow signs, with four duplicate false positives. Left-arrow and green-light camera performance remain untested. Sign detection is not complete traffic-rule control.

Copy the complete `sbc` directory to the Jetson working directory, including `arrow_weights.npy` and `trainning`. Use the existing environment containing OpenCV and NumPy. In a desktop session, from that directory:

```sh
python3 camera_preview.py --live --camera 0 --output snapshots --serial-port /dev/ttyACM0
```

Run offline replay checks with `python3 check_race.py`. A passing replay verifies synthetic-image behavior only.

Open the entire `firmware/meda_car` sketch directory in Arduino IDE, select UNO R4 WiFi and keep every header beside the sketch. Default configuration uses `CAR83_VISION_BENCH=1`, `CAR83_WHEELS_UP=0`, D4 stop input and `measuredForwardMmS=0`. Forward propulsion remains gated until commissioning requirements in the manual are satisfied. The optional wheels-up compile flag changes these gates and requires supervised stand testing.

## Validation and rule coverage

Implemented development features include black-line following, left/right arrow classification, remembering a direction for the next fork, serial requests and PWM output. Physical course acceptance remains pending.

The existing F-key start, ten-second lost-line lockout and two-dark-stripe finish detector reflect the earlier development scenario. The current rule adaptation record tracks the new electronic start, traffic signs and recovery requirements. Historical bench and race manuals describe their respective development versions.

This implementation belongs only to free competition 1 (driving school). It is not the precision-stopping controller for competition 2. See the [verified rule summary](../README.md).
