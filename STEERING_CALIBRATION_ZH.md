[English](STEERING_CALIBRATION.md) · **简体中文**

> 83 号车当前版本请看[统一固件与启动命令](projects/car83_unified/README_ZH.md)。旧版参数和固件仅适用于对应版本。

# 转向舵机标定

以下脉宽单位为 µs，左右以车辆前进方向为准。记录前轮摆正值，左右分别接近机械边界，出现干涉或堵转立即退回。工作限位应留安全余量，不能简单采用两端平均数。

| 车号 | 中位 (µs) | 左限位 (µs) | 右限位 (µs) | 左偏移 (µs) | 右偏移 (µs) | 日期 | 状态 |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 81 | 1449 | 1200 | 1660 | -249 | +211 | 2026-10-09 | User-reported measurements; loaded driving verification pending |
| 82 | 1550 | 1150 | 1950 | -400 | +400 | 2026-10-09 | User-reported measurements; loaded driving verification pending |
| 83 | 1700 | 1150 | 1950 | -550 | +250 | 2026-10-09 | Historical measurements retained; steering unresponsive as reported on 2026-10-23; wiring suspected, cause unconfirmed |

## 车辆配置

81 号车实测中位 1449，两端 1200 和 1660，左右行程不同。82 号车使用自己的记录。83 号车旧 150 m 配置中位 1700，曾报告转向无响应，需排查供电、接线和连杆。后续视觉版中位为 1822。切勿跨版本套用。

[CAL2 台架面板](pwm_bench_test/README_ZH.md)支持独立左右边界。旧对称比例仅用于理解历史版本。以下为原始示例，使用前核对车型。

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

```cpp
constexpr int kCar83SteeringCenterUs = 1700;
constexpr int kCar83SteeringLeftLimitUs = 1150;
constexpr int kCar83SteeringRightLimitUs = 1950;

// Clamp position to [-1, 1] before applying this mapping.
const float pulseUs = kCar83SteeringCenterUs + position *
    (position < 0.0f ? 550.0f : 250.0f);
```
