**English** · [简体中文](README_ZH.md)

[Windows monitor and pending field checks](projects/car83_unified/WEB.md)

# MEDA RC Control

## Run Car 83 on Jetson

[Desktop commands for both events](projects/car83_unified/README.md#jetson-desktop-launch) · [Shared UNO R4 WiFi sketch](projects/car83_unified/car83_unified.ino)

| Event | Python source | Installed directory on Jetson |
|---|---|---|
| [1 · Line following](projects/free_competition_1/README.md) | [competition_run.py](projects/free_competition_1/car83/sbc/competition_run.py) | `~/car83-competition-20261127/sbc/` |
| [2 · Precision stopping](projects/free_competition_2/README.md) | [precision_run.py](projects/free_competition_2/precision_stop/precision_run.py) | `~/free-competition2-20261204/precision_stop/` |

Use the complete commands above. Only one program can own the camera and serial port. The line runner needs `--unified`. Both runners can move the car after a sound trigger and save paired raw and annotated photos locally. The precision test retains a 6 m stop threshold until near-field calibration. Neither event has passed full-course acceptance.

## Programs by car

| Car | Tug of war | 150 m | Free competitions |
|---|---|---|---|
| [81](cars/81/README.md) | [Sketch](tug_car_81/tug_car_81.ino) | [Setup](race_150m_car_81/README.md) | — |
| [82](cars/82/README.md) | [Sketch](tug_car_82/tug_car_82.ino) | [Setup](race_150m_car_82/README.md) | — |
| [83](cars/83/README.md) | — | [Setup](race_150m_car_83/README.md) | [Line following](projects/free_competition_1/car83/README.md) · [Precision stop](projects/free_competition_2/precision_stop/README.md) |

## Guides and evidence

- [Tug of war](projects/tug_of_war/README.md) · [150 m](projects/race_150m/README.md) · [Event comparison](projects/free_competition/README.md)
- [Hardware tests](HARDWARE_TESTS.md) · [ESC calibration](ESC_CALIBRATION.md) · [Steering calibration](STEERING_CALIBRATION.md) · [Vision setup](projects/free_competition_1/car83/docs/STEERING_CALIBRATION.md)
- [Sign model](projects/free_competition_1/car83/models/README.md) · [24-epoch evaluation](projects/free_competition_1/car83/docs/FOCUS24_TRAINING_20261120.md) · [Pillar evaluation](projects/free_competition_2/precision_stop/RESULTS_20261204.md)

Keep all sketch headers together. Uploading replaces the installed firmware. Disconnect motor power before flashing. The unified firmware uses D5 1822 µs and D6 1515 µs at neutral. Check the actual wheels before driving.
