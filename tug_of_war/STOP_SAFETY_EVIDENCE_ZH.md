[English](STOP_SAFETY_EVIDENCE.md) · **简体中文** · [日本語](STOP_SAFETY_EVIDENCE.ja.md)

# 拔河安全验收旧版记录

仅适用于 [f5f065b](https://github.com/hjfxdxn/meda-rc-control/commit/f5f065b)。该版无回波或距离小于等于 20 cm 即停，现版允许无回波继续行驶。旧记录不能替代现版验收。

中立后等待三个非目标窗口、两个哨音匹配窗口，检查前方再开始计时。10 秒含 300 ms 加速，最后 27 ms 不发起新测距。停车后锁定到复位。

```text
Actual stop time = command timer duration
                 + software / PWM update delay
                 + ESC response and mechanical stopping time
```

```text
D_required = v × T_response + D_after_neutral + L_front + M
```

逐车记录电池、路面、负载、接近速度、响应时间、滑行、传感器偏移和余量。每车限时与障碍试验各至少三次，视频记录中立时间、车轮与车身静止时间、剩余距离、链接及判定。日文表格未填项表示尚待举证。
