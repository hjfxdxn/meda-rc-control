# MEDA RC Control

按车号与竞赛项目选择程序。每个 Arduino 草图目录包含该版本需要的头文件，上传后将替换板上原有程序。

**83 号车自由竞技①、②** 使用[统一 UNO 固件与 Jetson 启动说明](projects/car83_unified/README.md)。切换比赛时先退出上一程序，巡线启动时需带 `--unified`。

## 按车号查找

| 车号 | 拔河 | 150 m 自走 | 自由竞技① |
|---|---|---|---|
| [81 号车](cars/81/README.md) | [tug_car_81](tug_car_81/tug_car_81.ino) | [race_150m_car_81](race_150m_car_81/README.md) | 暂无专用程序 |
| [82 号车](cars/82/README.md) | [tug_car_82](tug_car_82/tug_car_82.ino) | [race_150m_car_82](race_150m_car_82/README.md) | 暂无专用程序 |
| [83 号车](cars/83/README.md) | 暂无专用程序 | [race_150m_car_83](race_150m_car_83/README.md) | [Jetson + UNO 视觉程序](projects/free_competition_1/car83/README.md) |

## 按项目查找

- [拔河](projects/tug_of_war/README.md) — 81、82 号车的声音启动与牵引程序。
- [150 m 自走](projects/race_150m/README.md) — 81、82、83 号车独立配置与旧开发版本。
- [自由竞技①：ライントレース教習場](projects/free_competition_1/car83/README.md) — 83 号车的 Jetson 视觉、UNO 串口控制、模拟画面与手册。
- [公共硬件测试](HARDWARE_TESTS.md) — 麦克风、超声波、串口、PWM 与 Wi-Fi 调试。

## 当前状态

自由竞技①目录收录 11 月 13 日的开发程序。新教习场规则要求的电子音起步、一时停止、信号灯、徐行和禁止驶入仍需整合与验证，详见[规则适配记录](projects/free_competition_1/car83/docs/RULES_UPDATE_ZH.md)。

83 号车的 150 m 版本保存了旧配置（转向中位 1700 µs、电调中位 1515 µs），视觉版本使用后续标定（1822 µs、1545 µs）。上传前核对所选项目及标定记录。

公共标定记录见 [ESC](ESC_CALIBRATION.md) 与 [转向](STEERING_CALIBRATION.md)。83 号车视觉实验的后续记录见[项目内标定表](projects/free_competition_1/car83/docs/STEERING_CALIBRATION.md)。

## Separate free competitions

November 20 update: car 83 now includes a seven-class YOLO26n detector, map-based camera simulator, camera capture and training tools, and power-loss recovery. The [latest model](projects/free_competition_1/car83/models/README.md) and [24-epoch comparison](projects/free_competition_1/car83/docs/FOCUS24_TRAINING_20261120.md) are available. Complete traffic-rule control and real-course acceptance remain pending.

- [Competition 1: driving school](projects/free_competition_1/README.md): existing car 83 line, arrow and fork program.
- [Competition 2: precision stopping](projects/free_competition_2/README.md): separate requirements and development plan; no competition 2 controller implemented yet.
- [Rule comparison and open questions](projects/free_competition/README.md).
