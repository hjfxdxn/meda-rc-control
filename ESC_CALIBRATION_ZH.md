[English](ESC_CALIBRATION.md) · **简体中文**

> 83 号车当前版本请看[统一固件与启动命令](projects/car83_unified/README_ZH.md)。旧版参数和固件仅适用于对应版本。

# 电调标定记录

各车的电调、方向和起转阈值不同。以下为历史记录，单位 µs。先断开动力接线，架空驱动轮，确认共地、供电、模式与电池类型，再测试中立和小幅偏移。起转阈值不能直接用作制动量。禁止将动力电压接到 UNO 的 5V 或信号端。

| 车号 | 名称 | 底盘 | 电机 | 电调 |
|---|---|---|---|---|
| 81 | KURUMA | Tamiya TT-02, on-road | MABUCHI RS-540SH-6527, 9.6 V specification | Tamiya TEU-105BK |
| 82 | Shako chan GO | Tamiya TT-02B, off-road | Tamiya OP.930 Super Stock BZ, 23T | Hobbywing QuicRun WP 1060 Brushed |
| 83 | BU-BU | Tamiya TC-01, Formula E GEN2 | Tamiya OP.1895 Brushless Motor 02 Sensored, 21.5T | Tamiya TBLE-04S, item 45069 |

## 各车注意事项

- 81 号 TEU-105BK 供电 6.6–7.2 V，电机铭牌 9.6 V 不代表电调可用该电压。核对电机兼容性及 BEC 电流。前进和倒车输出不对称。
- 82 号 QuicRun WP 1060 为有刷电调。先查运行和电池跳线，刹车、倒车动作会随模式变化。1530 只是暂定中立。
- 83 号 TBLE-04S 先确认有刷或无刷模式及电池保护配置。2026-11-27 在 1545 仍持续有动力，1580、1595、1645 的前进试验不能证明中立可靠。诊断版改为 D6 1515、D5 1822。1415 未实现为制动。详见[当天记录](projects/free_competition_1/car83/docs/UPDATE_20261127_ZH.md)。

## 待测与复核

| 车号 | 模式与电池设置 | 中立区间 (µs) | 选用中立 (µs) | 前进起转 (µs) | 反向起转 (µs) | 已验证周期 (µs) | 状态 |
|---|---|---|---|---|---|---|---|
| 81 | TBD | TBD | TBD | 1340 | 1680 | TBD | Starting thresholds reported by user, 2026-10-23; 1510 us midpoint is a neutral candidate, not verified |
| 82 | TBD | TBD | TBD | 1430 | 1580 | TBD | Starting thresholds reported by user, 2026-10-23; partial calibration |
| 83 | TBD | TBD | TBD | 1560 | 1470 | TBD | Starting thresholds reported by user, 2026-10-23; 1515 us midpoint is a neutral candidate, not verified |

逐车记录电调模式、电池、中立上下限、首次稳定起转、负载下响应和回中后的滑行。保留安全余量。150 m 试验预设和声控测试分别使用自己的配置，不可跨车套用。英文版列出厂商依据、模式表和测试参数。
