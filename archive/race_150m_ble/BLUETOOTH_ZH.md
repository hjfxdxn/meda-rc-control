[English](BLUETOOTH.md) · **简体中文**

# 150 m 蓝牙控制存档

此版用于 82 号车。安装 ArduinoBLE，上传含头文件的 race_150m.ino。默认广播和回报传感器，电机 PWM 禁用。用 HTTPS 提供同目录的 ble_panel.html 与 ble_panel.js，iOS 可使用 Bluefy，桌面可使用支持 Web Bluetooth 的 Chrome 或 Edge。

选择 MEDA-82-XXXX，后缀标识板卡。连接后保持 Idle，先读取再修改参数。页面保持前台、屏幕常亮。切换模式和断连前先停车。先架空验证机械方向、超时与失联行为，不能依赖浏览器持续在线。

## 参数键与范围

| 参数键 | 含义 | 范围 |
|---|---|---|
| n | ESC neutral | 1000–2000 us |
| f | Forward test endpoint and automatic drive pulse | 1000–2000 us |
| r | Reverse test endpoint | 1000–2000 us |
| c / l / u | Steering center / left / right | 900–2100 us; full ordering validated before motion |
| stop | Front stop distance | 2–399 cm |
| side | Side target distance | 2–400 cm |
| gain | Steering gain ×10 | 1–200, meaning 0.1–20 us/cm |
| limit | Maximum automatic correction | 1–400 us, must fit steering bounds |
| time | Run watchdog | 1–300 seconds |
| win | Consecutive matching audio windows | 1–20; still requires rule verification |
| sideR | Direction of J4 (Echo D11) | 0=left, 1=right |

## GATT 状态包偏移

| 偏移 | 数值 |
|---|---|
| 0 | Protocol version 1 |
| 1 | Mode 0 Idle / 1 Manual / 2 Automatic |
| 2 / 3 | Controller state / stop reason, see README |
| 4 | Flags: bit0 PWM ready, bit1 STOP latched, bit2 motor-enable build flag, bit3 automatic confirmation flag |
| 5 | Vehicle number |
| 6 / 8 | Front / side distance in mm; 65535 means invalid |
| 10 / 12 | Last ESC / steering pulse in us; zero means not initialized |
| 14 / 16 | RMS ×10 / tone ratio ×1000 |
| 18 / 19 | A/B diagnostic character / side direction (0 left, 1 right) |

按英文版的 UUID、字节序与命令格式联调。测量实际更新周期和响应延迟，确认中立、传感器超时和停止锁定后再接入负载。
