[English](README.md) · **简体中文**

[Windows 网页监控与待验证事项](projects/car83_unified/WEB_ZH.md)

# MEDA 遥控车项目

## 83 号车 Jetson 启动入口

[两个项目的远程桌面启动命令](projects/car83_unified/README_ZH.md#jetson-桌面启动) · [共用 UNO R4 WiFi 固件](projects/car83_unified/car83_unified.ino)

| 比赛 | Python 源码 | Jetson 安装目录 |
|---|---|---|
| [① 巡线教习场](projects/free_competition_1/README_ZH.md) | [competition_run.py](projects/free_competition_1/car83/sbc/competition_run.py) | `~/car83-competition-20261127/sbc/` |
| [② 精确停车](projects/free_competition_2/README_ZH.md) | [precision_run.py](projects/free_competition_2/precision_stop/precision_run.py) | `~/free-competition2-20261204/precision_stop/` |

请使用上方完整命令。每次只运行一个项目，巡线需加 `--unified`。两者均可在声音触发后驱动车辆，并在本机成对保存原图和识别图。精确停车在近距离标定完成前保留 6 m 停车阈值。两项均未完成全程实车验收。

## 按车号选择

| 车号 | 拔河 | 150 m 自走 | 自由竞技 |
|---|---|---|---|
| [81](cars/81/README_ZH.md) | [程序](tug_car_81/tug_car_81.ino) | [说明](race_150m_car_81/README_ZH.md) | — |
| [82](cars/82/README_ZH.md) | [程序](tug_car_82/tug_car_82.ino) | [说明](race_150m_car_82/README_ZH.md) | — |
| [83](cars/83/README_ZH.md) | — | [说明](race_150m_car_83/README_ZH.md) | [巡线](projects/free_competition_1/car83/README_ZH.md) · [精确停车](projects/free_competition_2/precision_stop/README_ZH.md) |

## 手册与试验记录

- [拔河](projects/tug_of_war/README_ZH.md) · [150 m](projects/race_150m/README_ZH.md) · [两项比赛对照](projects/free_competition/README_ZH.md)
- [硬件测试](HARDWARE_TESTS_ZH.md) · [电调标定](ESC_CALIBRATION_ZH.md) · [转向标定](STEERING_CALIBRATION_ZH.md) · [视觉版标定](projects/free_competition_1/car83/docs/STEERING_CALIBRATION_ZH.md)
- [标志模型](projects/free_competition_1/car83/models/README_ZH.md) · [24 轮对比](projects/free_competition_1/car83/docs/FOCUS24_TRAINING_20261120_ZH.md) · [方柱识别评估](projects/free_competition_2/precision_stop/RESULTS_20261204_ZH.md)

烧录前断开电机动力，保留草图同目录的全部头文件。上传会替换原固件。统一固件中立输出为 D5 1822 µs、D6 1515 µs，行驶前需核对实际车轮状态。
