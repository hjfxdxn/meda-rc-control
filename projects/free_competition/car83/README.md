# Car 83 — Jetson vision and UNO control

This directory packages the November 13 development program. Read the [current rule adaptation record](docs/RULES_UPDATE_ZH.md) before preparing for the driving-school competition.

| Component | Entry point |
|---|---|
| UNO R4 WiFi firmware | [meda_car.ino](firmware/meda_car/meda_car.ino) |
| Vehicle pulse configuration | [VisionBenchConfig.h](firmware/meda_car/VisionBenchConfig.h) |
| Jetson camera and controls | [camera_preview.py](sbc/camera_preview.py) |
| Line and arrow recognition | [track_vision.py](sbc/track_vision.py) |
| Remembered direction and race state | [race_state.py](sbc/race_state.py) |
| USB serial protocol | [vision_serial.py](sbc/vision_serial.py) |
| Visual replay checks | [check_race.py](sbc/check_race.py) |
| Browser course simulator | [track-simulator.html](sbc/trainning/track-simulator.html) |
| Chinese commissioning manual | [CAR83_RACE_ACCEPTANCE_ZH.md](docs/CAR83_RACE_ACCEPTANCE_ZH.md) |
| English commissioning manual | [CAR83_RACE_ACCEPTANCE.md](docs/CAR83_RACE_ACCEPTANCE.md) |

## Running the existing program

Copy the complete `sbc` directory to the Jetson working directory, including `arrow_weights.npy` and `trainning`. Use the existing environment containing OpenCV and NumPy. In a desktop session, from that directory:

```sh
python3 camera_preview.py --live --camera 0 --output snapshots --serial-port /dev/ttyACM0
```

Run offline replay checks with `python3 check_race.py`. A passing replay verifies synthetic-image behavior only.

Open the entire `firmware/meda_car` sketch directory in Arduino IDE, select UNO R4 WiFi and keep every header beside the sketch. Default configuration uses `CAR83_VISION_BENCH=1`, `CAR83_WHEELS_UP=0`, D4 stop input and `measuredForwardMmS=0`. Forward propulsion remains gated until commissioning requirements in the manual are satisfied. The optional wheels-up compile flag changes these gates and requires supervised stand testing.

## Validation and rule coverage

Implemented development features include black-line following, left/right arrow classification, remembering a direction for the next fork, serial requests and PWM output. Physical course acceptance remains pending.

The existing F-key start, ten-second lost-line lockout and two-dark-stripe finish detector reflect the earlier development scenario. The current rule adaptation record tracks the new electronic start, traffic signs and recovery requirements. Historical bench and race manuals describe their respective development versions.
