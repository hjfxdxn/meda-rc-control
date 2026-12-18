[English](README.md) · **简体中文**

> 83 号车当前版本请看[统一固件与启动命令](../../car83_unified/README_ZH.md)。旧版参数和固件仅适用于对应版本。

# 83 号车 · 巡线与标志识别

当前入口为 [competition_run.py](sbc/competition_run.py)，配合[统一固件](../../car83_unified/car83_unified.ino)。下列文件也包含早期预览和台架版本。

| 组件 | 入口 |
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

## 仅预览摄像头

在本项目根目录执行，无串口控制。

```sh
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python sbc/camera_preview.py \
  --live --camera 0 --output snapshots \
  --yolo-model models/screen_yolo26n_v2_focus24.pt --yolo-device 0 --yolo-conf 0.5
```

复用的 21 张屏幕回放图在置信度 0.5 下检出 19/20，有 4 个重复误检。右转 6/6、徐行 5/5。左转和绿灯尚无对应实拍评价。

## 历史开发版

完整复制 sbc、arrow_weights.npy 与 trainning。在 sbc 目录执行 python3 check_race.py 验证回放。以下命令会打开串口，仅供匹配的旧版台架使用，先架空驱动轮。

```sh
python3 camera_preview.py --live --camera 0 --output snapshots --serial-port /dev/ttyACM0
```

旧 firmware/meda_car 保留所有头文件，默认 CAR83_VISION_BENCH=1、CAR83_WHEELS_UP=0、D4 停止输入、measuredForwardMmS=0。完成[台架验收](docs/CAR83_BENCH_MANUAL_ZH.md)前不得放开动力。旧 F 键起步、丢线十秒和双黑横线终点仅对应早期场景。
