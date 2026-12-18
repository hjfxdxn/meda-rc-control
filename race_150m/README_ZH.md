[English](README.md) · **简体中文**

# 82 号车 150 m 开发版

此版固定选择 82 号车，电机和转向 PWM 已启用。断开电机动力上传 race_150m.ino 和全部头文件，首次通电架空车轮。USB 供板卡，电调电池供电机。自动模式手机断开仍能行驶，手动模式有 700 ms 指令超时。

## 试验预设

| 设置 | 数值 |
|---|---|
| Vehicle | 82 |
| ESC neutral | 1530 us, provisional legacy bench value |
| Custom / Slow / Normal | 1200 / 1410 / 1380 us |
| Reverse test endpoint | 1580 us |
| Steering left / center / right | 1150 / 1550 / 1950 us |
| Front obstacle stop | Valid reading at or below 80 cm |
| Side reference | Left, 60 cm target |
| Side correction | 1 us/cm, limited to +/-50 us |
| Maximum run time | 180 seconds |
| Maximum measurement age | 1000 ms |

仅 1430 µs 为记录的前进起转阈值，其他速度、停车距离和增益需实测。新鲜无回波允许通行，侧方无有效回波时转向回中。不要把无回波当作前方已确认安全。

## 连接与诊断

连接 MEDA-Race82 热点，打开 http://192.168.4.1，先进入 Idle，再核对板号、模式、声音判定和距离。检查停止按钮和失联行为。以下为原版接线与协议参数。

| 接线 | UNO R4 WiFi |
|---|---|
| Front HC-SR04, J7 | TRIG D8 / ECHO D12 |
| Left HC-SR04, J4 | TRIG D9 / ECHO D11 |
| KY-037 | AO A0 / DO D7; AO drives recognition |
| Steering | D5, 50 Hz |
| 电调 | D6, 100 Hz |
| TRU-08 inputs | D2/D3 reserved, not implemented |
