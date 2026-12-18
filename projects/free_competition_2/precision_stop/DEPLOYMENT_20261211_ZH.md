[English](DEPLOYMENT_20261211.md) · **简体中文**

> 83 号车当前版本请看[统一固件与启动命令](../../car83_unified/README_ZH.md)。旧版参数和固件仅适用于对应版本。

# 2026-12-11 · 声音起步集成部署

Jetson 的 12 个源码、头文件和文档哈希与本地一致。当天烧录独立 car83_precision，协议 ps1/pstop1。电机动力断开，BOSSA 完成写入。两次打开串口分别收到 60 和 61 条 DISARMED 回报，D5 1822 µs、D6 1515 µs，最后麦克风 RMS 约 6。

只发送 RESET 与 IDLE，未发送 ARM 或 RUN。Jetson 集成测试和 --help 通过。未测物理 PWM、前轮直行、实际哨音、动力或制动距离。当时未保存 steering_trim.json，后续可显式使用[临时微调](AUTO_TRIM_ZH.md)。训练与拍照更新见[当日记录](SESSION_20261211_ZH.md)。
