[English](STOP_DESIGN_CALCULATION.md) · **简体中文** · [日本語](STOP_DESIGN_CALCULATION.ja.md)

# 拔河停车设计与计算

81、82 号车使用 A0 麦克风、D8/D12 前方超声波、D5 转向、D6 电调。中立至少 3 秒，连续三个安静窗口后，两个约 50 ms 窗口达到各车 RMS 50 / 10 门限并检查前方后起步。300 ms 内，81 号从 1240 过渡至 1200 µs，82 号从 1330 过渡至 1100 µs。

## 限时与测距

```cpp
startedAt = micros();

if (phase == Phase::Pulling && uint32_t(micros() - startedAt) >= RUN_US) {
  stopPull("10 second limit");
  return;
}
```

```text
Guard time = 25,000 + 2,000 = 27,000 us
Final ranging cutoff = 10.000 - 0.027 = 9.973 s
```

10 秒包含加速，使用无符号差值处理溢出。最后 27 ms 停止发起测距，避免等待 25 ms 回波。有回波且小于 20 cm 锁停，无回波或超范围仍允许行驶。

```text
Distance [cm] = echo duration [us] × 0.01715
Echo duration at 20 cm = 20 / 0.01715 ≈ 1,166 us
Echo duration at 400 cm = 400 / 0.01715 ≈ 23,324 us
```

```text
D_required = v × T_response + D_after_neutral + L_front + M
```

逐车测量接近速度、最坏响应时间、回中滑行、传感器到车头距离及安全余量。60 ms 周期加 25 ms 回波等待只是估计。带载重复试验并用视频核对中立与实际静止时刻。清场后才复位。
