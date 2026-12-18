[English](HARDWARE_TESTS.md) · **简体中文**

# 硬件测试入口

在 Arduino IDE 安装 UNO R4 Boards 并选择 UNO R4 WiFi 与实际串口。草图与同目录头文件一起保留。上传前断开动力。使用浏览器前先关闭串口监视器和绘图器。在 Chrome 或 Edge 打开下载后的本地 HTML，点击连接并选择设备。重新烧录前断开浏览器串口。

| 测试 | Arduino 草图 | 浏览器界面 | 串口波特率 |
|---|---|---|---|
| Microphone + HC-SR04 | [microphone_test.ino](microphone_test/microphone_test.ino) | [sensor_monitor.html](microphone_test/sensor_monitor.html) | 115200 |
| Sound-triggered ESC reverse test | [start_test.ino](start_test/start_test.ino) | Serial Monitor | 115200 |
| ESC + steering servo PWM | [pwm_bench_test.ino](pwm_bench_test/pwm_bench_test.ino) | [control_panel.html](pwm_bench_test/control_panel.html) | 115200 |
| 150 m development (sound start, motor enabled) | [race_150m.ino](race_150m/race_150m.ino) | [Wi-Fi setup](race_150m/README.md) | 115200 |

## 接线

| 模块 | 模块引脚 | UNO R4 WiFi |
|---|---|---|
| Microphone (5V-compatible module with AO/DO outputs) | VCC / + | 5V |
| Microphone | GND / G | GND |
| Microphone | AO | A0 |
| Microphone | DO | D7 |
| HC-SR04 | VCC | 5V |
| HC-SR04 | GND | GND |
| HC-SR04 | Trig | D9 |
| HC-SR04 | Echo | D11 |

麦克风 AO 用于音量采样，DO 仅作辅助。先验证距离回波和环境噪声，再用实哨检查误触发。PWM 测试需架空车轮，确认中立和机械限位。[声控电调测试](start_test/README_ZH.md)会实际驱动电机。编译成功不能证明车辆能安全停车。
