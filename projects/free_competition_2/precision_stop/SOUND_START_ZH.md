[English](SOUND_START.md) · **简体中文**

> 下方为 12 月 11 日独立固件记录。当前共用固件使用单个约 50 ms 的 RMS 窗口，二档为 1765 µs。详见[当前测试说明](../../car83_unified/WEB_ZH.md)。

> 83 号车当前版本请看[统一固件与启动命令](../../car83_unified/README_ZH.md)。旧版参数和固件仅适用于对应版本。

# 自由竞技②：声音起步与停车流程集成测试

更新日期：2026-12-11。源码已部署到 Jetson，独立 UNO 固件已烧录；两次串口重开
共收到 121 条有效 DISARMED 回报，D5=1822、D6=1515。未发送 ARM/RUN，尚未完成
声音起步或动力实测。直行中位仍未保存确认。这不是可直接用于比赛的精确停车完成版。

## 文件与协议

- Jetson 入口：`precision_run.py`。
- 声音状态与独立串口线程：`precision_session.py`、`precision_protocol.py`。
- 行驶策略：`precision_policy.py`。
- UNO：`firmware/car83_precision/car83_precision.ino`，保留同目录头文件。
- 新协议：`ps1 / pstop1`。不能与自由竞技①的 v2/car2 或采集版 cap2/ccap2 混用。
- 麦克风模拟输出接 UNO A0，转向 D5，ESC D6，信号地共地。

## 自动启动顺序

1. Jetson 打开摄像头、加载模型，连接后先发送中立 RESET。
2. 核对 UNO 回报的舵机中位与本机已确认值一致；完整双柱和测距稳定可用后自动 ARM。
3. UNO 采集约 3 秒背景音，始终保持 ESC 中立。
4. 连续 3 个安静窗口后进入 WAIT_SOUND。阈值为 `max(bg × 1.5, bg + 8, 10)`。
5. 连续两个约 50 ms 的窗口超过阈值后进入 RUNNING；Jetson 才发送非零前进档位。
6. 进入减速距离后降至低速；到停止距离后请求中立并锁定停止。

该声音检测不限定电子哨声频率。拍手、碰撞等超过阈值的声音也可能触发，
真实起步延迟和现场抗干扰能力尚未验证。

## 首轮测试范围

默认 8 m 开始低速、6 m 停车，15 秒运行上限。原因是已知照片在 5 m 及更近
开始出现柱子截断，不能把离线中远距离结果当作终点附近精度。
可用 `--slow-distance` 和 `--stop-distance` 调整，但近距离方法未验证前不要缩小
到终点附近。测距丢失时直接锁定停车，不使用旧距离或计时猜测继续前进。

主机每 100 ms 发包；视觉超时 250 ms、回报超时 500 ms、UNO 重启或故障会锁定
停止。UNO 另有 350 ms 命令看门狗。恢复后必须重新准备，不自动续行。
中立请求不等于车轮已瞬时停止，实际滑行距离仍需测量。

速度是两个待验证的 PWM 档位：低速 1615 µs、较高档 1665 µs，中立 1515 µs。
没有使用 ±500 µs。距离阈值不是基于实测速度的刹车距离模型。

## 转向中位

可选的 [自动临时中位补偿](AUTO_TRIM_ZH.md) 通过 `--auto-trim` 启用，包含渐进虚位试探、
无改善回退和低速限制。它允许从尚未确认的固件中位开始受控试验，但不自动保存永久标定。
下面是未启用该选项时的手动标定流程。

先使用停车微调程序实际摆正前轮并保存 `steering_trim.json`。
将测得中位填入新固件 `PrecisionConfig.h` 的 `servoCenterUs`，再编译上传。
当前默认 1822 µs 尚未重新确认。运行时二者不一致会阻止自动准备。
新程序以该中位为中心输出最多 ±80 µs 的视觉纠偏，不将画面方向当作车身航向测量。

## 只看图像，不控制车辆

在已部署文件的 Jetson 图形桌面终端执行：

```bash
cd /home/mech/free-competition2-20261204/precision_stop
PYTHONNOUSERSITE=1 /home/mech/miniconda3/envs/car83-yolo26/bin/python precision_run.py \
  --weights runs_real/pillar_real_v1/weights/best.pt --camera 0
```

默认无串口控制，显示 OBSERVE_ONLY。本版本请求实际支持的 960×544。
测距暂用该模式下的实验性中缝换算系数，双柱中心间距 2.10 m、车头偏移 0.09 m。
不会将 640×480 公开标定参数错误套到这里。

## 配套部署后的声音起步测试

仅在确认转向中位、实际中立停车及低速方向后使用。上传固件会重启 UNO，
烧录前断开电机动力；此文档中的命令没有由助手执行。

```bash
PYTHONNOUSERSITE=1 /home/mech/miniconda3/envs/car83-yolo26/bin/python precision_run.py \
  --weights runs_real/pillar_real_v1/weights/best.pt --camera 0 \
  --drive --serial /dev/ttyACM0 --experimental-ranging
```

`--experimental-ranging` 明确启用尚未完成独立验证的测距，仅供受控测试。
串口路径按实际 UNO 设备选择。省略此选项或缺少已确认中位时拒绝启用行驶。

- 默认自动准备并等待声音；`--manual-arm` 改为按 A 准备。
- 空格：锁定停车。
- R：重置到 DISARMED；重新识别稳定后按 A 再标定背景音。
- Q、Esc、关闭窗口或 Ctrl+C：请求停车并退出。
- 串口 I/O 失败后重新启动程序，核对设备和固件；不自动重连续行。
- `--headless` 可无窗口运行，Ctrl+C 停车退出。

状态日志保存在本机 `precision_logs/`，不公开上传。
