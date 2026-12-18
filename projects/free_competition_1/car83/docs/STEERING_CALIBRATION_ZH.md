[English](STEERING_CALIBRATION.md) · **简体中文**

> 83 号车当前版本请看[统一固件与启动命令](../../../car83_unified/README_ZH.md)。旧版参数和固件仅适用于对应版本。

# 视觉台架转向标定

| 车号 | 中位 (µs) | 左限位 (µs) | 右限位 (µs) | 左偏移 (µs) | 右偏移 (µs) | 日期 | 状态 |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 81 | 1449 | 1200 | 1660 | -249 | +211 | 2026-10-09 | User-reported measurements; loaded driving verification pending |
| 82 | 1550 | 1150 | 1950 | -400 | +400 | 2026-10-09 | User-reported measurements; loaded driving verification pending |
| 83 | 1700 | 1150 | 1950 | -550 | +250 | 2026-10-09 | User-reported measurements; center alignment and loaded driving verification pending |
| 83 | 1822 | 1150 | 1950 | -672 | +128 | 2026-11-13 | Updated center; endpoints retained from October |

单位为 µs。81 号车以 1449 为中位，不能按端点平均值重设。82 号车使用自身参数。以下示例用于理解旧版映射。

```cpp
constexpr int kCar81SteeringCenterUs = 1449;
constexpr int kCar81SteeringLeftLimitUs = 1200;
constexpr int kCar81SteeringRightLimitUs = 1660;

// Clamp position to [-1, 1] before applying this mapping.
// Negative position uses the left span; positive position uses the right span.
const float pulseUs = kCar81SteeringCenterUs + position *
    (position < 0.0f ? 249.0f : 211.0f);
```

```cpp
constexpr int kCar82SteeringCenterUs = 1550;
constexpr int kCar82SteeringLeftLimitUs = 1150;
constexpr int kCar82SteeringRightLimitUs = 1950;

// Clamp position to [-1, 1] before applying this mapping.
const float pulseUs = kCar82SteeringCenterUs + position * 400.0f;
```

## 83 号车更新

11 月实测摆正为 1822，替代旧值 1700。沿用 10 月记录的左端 1150、右端 1950，左右行程分别 672 与 128。台架版按两侧独立映射，请求幅度 12 度即到边界，无效或零请求回中。实际首动点、换向虚位、负载和连杆余量均需实测。
