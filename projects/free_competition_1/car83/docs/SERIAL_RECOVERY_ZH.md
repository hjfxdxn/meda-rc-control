[English](SERIAL_RECOVERY.md) · **简体中文**

# 2026-11-27 · 串口恢复

当时的巡线程序要求通过校验的 car2 回报。诊断固件输出 NEUTRAL_ONLY 并忽略命令，收到后报告 FIRMWARE_MISMATCH。缺少设备与固件不匹配应分别处理。

中立 RESET 发出后，5 秒内必须收到匹配序号和 DISARMED，否则锁定 HANDSHAKE_TIMEOUT 并请求 STOP。I/O 异常保留 FAULT 原因、清除行驶请求并尝试停止。断线时无法保证 STOP 送达，UNO 依靠看门狗回中。

检查数据线和设备路径，优先使用 /dev/serial/by-id/。按 R 显式重开原串口，等待 DISARMED 后按 A 重新准备。禁止自动续行。用错误固件、无回报、断开重连及状态文件写入失败验证故障隔离。此记录仅代表当时本地版本。
