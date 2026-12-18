[English](README.md) · **简体中文**

# 麦克风与前方超声波联测

将 microphone_front_test.ino 和 ra0020_classifier.h 放在同一目录，选择 UNO R4 WiFi 上传，打开 115200 波特串口监视器。

| 设备 | 引脚 |
|---|---|
| Front HC-SR04 Trig | D8 |
| Front HC-SR04 Echo | D12 |
| Microphone AO | A0 |
| Microphone DO (optional diagnostic) | D7 |
| Sensor supply | 5V and common GND |

在前方 50–100 cm 放一块正对传感器的纸板。Distance_cm 单位为厘米，−1 表示 40 ms 内未取得完整回波。RMS 门限 10，Tone 门限 0.65。检查 Timing_OK、MaxLate_us、LateSamples 和 Clipped。Start:1 仅表示音频匹配已锁存，不代表车辆行驶。复位后重新检查。
