[English](README.md) · **简体中文**

# 电调与转向 PWM 台架

断开动力，架空驱动轮。将 pwm_bench_test.ino 与 wifi_bench.h、control_panel_page.h 一起上传至 UNO R4 WiFi。通过 USB 或车载热点操作，Wi-Fi 面板只调参。热点凭据见英文版，公共环境请先修改 kBenchPassword。连接后保持无互联网的网络，打开 http://192.168.4.1，选择 Connect Wi-Fi。

## 标定顺序

1. 核对车号、板卡 MAC、信号共地和供电。装载对应转向配置，确认电调中立后才接动力。
2. 电调从中立小步向两侧试探，每次回中检查是否停稳。记录中立范围、起转方向与阈值。换向时先查电调模式，禁止用反转代替制动。
3. 转向先摆正前轮，再分别测左右限位，检查连杆干涉，预留余量。CAL2 支持不对称行程。
4. 请求中立并断开动力后再更换连接。面板读数是请求值，需与实际动作核对。

## 原版参数及串口对照

请在英文版核对原板卡 MAC 与热点对应关系。

| 设置 | 旧面板 | CAL2 面板 |
|---|---|---|
| ESC scale | 0.1-1.5 us per percent | 0.1-6.0 us per percent |
| ESC output | Neutral minus offset, limited to +/-150 us | Neutral minus offset, clipped to 1000-2000 us |
| ESC neutral | Fixed at 1530 us | Editable, initially 1530 us |
| Steering scale | Up to 4 us per percent | Up to 8 us per percent |
| Steering center | 1422-1622 us | Within the applied limits; supports 1700 us |
| Steering bounds | Symmetric +/-400 us | Independent left/right limits enforced by firmware |

| 车号 | 左端 (µs) | 中位 (µs) | 右端 (µs) |
|---|---:|---:|---:|
| 81 | 1200 | 1449 | 1660 |
| 82 | 1150 | 1550 | 1950 |
| 83 | 1150 | 1700 | 1950 |

| 指令 | 含义 |
|---|---|
| `?` | Help and CAL2 configuration |
| `n` or `x` | Request neutral on both channels |
| `t120` | ESC pulse = configured neutral minus 120 us |
| `s-50` | Steering pulse = configured center minus 50 us, clipped to limits |
| `e1530` | Set ESC neutral to 1530 us |
| `c1700` | Set steering center to 1700 us, if within applied limits |
| `g1700,1150,1950` | Apply center, left limit and right limit together |
| `f` / `b` | Increase/decrease throttle offset by 10 us; names do not prove physical direction |
| `l` / `r` | Request a 50 us steering offset, clipped to limits |
