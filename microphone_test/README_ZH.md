[English](README.md) · **简体中文**

# 电子哨音与距离传感器测试

保留 ra0020_classifier.h，上传 microphone_test.ino。用 Chrome 或 Edge 打开本地 sensor_monitor.html。麦克风 AO 接 A0，DO 接 D7，5V 兼容模块接 5V，HC-SR04 Trig 接 D9、Echo 接 D11，所有模块共地。断电接线。

## 操作与诊断

复位后保持约一秒安静。连续三个有效非目标窗口后进入 ARMED。播放约一秒 RA0020 的 A 或 B 音，连续两个窗口匹配后 Start:1、STARTED 和板载灯保持，直到复位。上电时已有目标音可能阻止准备。

两种参考音的载频都接近 3.2 kHz。结合音量、音调、削波和采样延迟判断，不能仅凭 A/B 分类推断现场可靠性。分别记录静音、背景噪声、拍手与真实哨音的响应，并核对距离回波。
