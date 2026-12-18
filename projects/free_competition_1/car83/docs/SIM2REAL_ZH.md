[English](SIM2REAL.md) · **简体中文**

# 83号车：先闭环模拟，再迁移实车

> 2026-11-27 最新状态：模拟按用户要求暂停。用户随后要求将实验修改更新到实车测试版，
> 因此相关候选逻辑已复制为独立实车模块；整场模拟尚未通过。下文保留模拟器的操作说明。

## 这是独立的整体模拟版

```text
模拟车辆位置、朝向
    ↓ 投影提供的赛道地图和学校原版标志
640×480 虚拟摄像头图像
    ↓ 实际运行已训练的 YOLO26n 和现有 OpenCV
标志、黑线、分支、横向指示线识别
    ↓ 同一套交通规则和路径决策
v2 转向角、速度档位
    ↓ TCP 传送完全相同格式的命令
虚拟 UNO：起步状态、校验、序号、看门狗
    ↓ 自行车运动模型
更新车辆位置和朝向，生成下一帧图像
```

车辆不会沿预设绿色路线自动播放，也不会自动吸附到黑线上。如果算法走偏，
虚拟车会真的走偏，摄像头看到的黑线也会偏移。网页中的浅绿色只是地图参考路线，
橙色才是实际模拟轨迹。YOLO 只接收渲染图像，不接收模拟器中的真实标志坐标或类别。

本版入口只提供虚拟摄像头和 TCP 连接，不提供真实摄像头或 USB 控制选项。
正式 `competition_run.py` 和 UNO 固件保持原样。共享的识别和决策模块在本次未改动。

## 文件

| 文件 | 作用 |
|---|---|
| `sbc/competition_sim.py` | 模拟专用完整程序，启动自动标定背景音 |
| `sbc/simulator_server.py` | 网页服务、虚拟 UNO、车辆运动积分 |
| `sbc/simulator_camera.py` | 按车辆位置/朝向生成图像，加载学校原版标志 |
| `sbc/simulator_link.py` | 与 USB 同样格式的 v2 TCP 收发 |
| `sbc/uno_simulator.html` | 地图、车辆、轨迹、Jetson 识别预览和状态 |
| `sbc/sim_smoke.py` | 有时限的真实 YOLO 闭环冒烟测试，不操作硬件 |
| `sbc/test_simulator.py` | 运动、图像反馈、通信和信号灯测试 |

Jetson 独立目录：`/home/mech/car83-sim-20261127`。

## 启动：两个终端和一个网页

终端1启动模拟环境：

```bash
cd ~/car83-sim-20261127
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python sbc/simulator_server.py --host 0.0.0.0
```

电脑浏览器打开 `http://192.168.68.78:8765`，IP改变时使用Jetson的新IP。
如果服务已经运行，不要重复启动。网页只显示模拟器，不连接实际车辆。

终端2启动识别与控制程序：

```bash
cd ~/car83-sim-20261127
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python sbc/competition_sim.py \
  --headless --yolo-model models/screen_yolo26n_v2_focus24.pt --yolo-device 0 \
  --server http://127.0.0.1:8765 --simulator 127.0.0.1:8766 \
  --output snapshots/closed-loop
```

程序不使用真实摄像头，所以不需要把USB摄像头对着电脑，也不需要接UNO。
在纯SSH环境也可以运行，网页显示Jetson识别后的图像。

1. 启动后自动进行约3秒虚拟背景音标定，不必按A。
2. 网页显示 `WAIT_SOUND` 后，点击 **Simulate start sound**。
3. 观察虚拟车、橙色轨迹、绿线、转角、drive档位及D5/D6等效脉宽。
4. 信号灯默认红色；车辆到信号灯前停车后，点击 **Signal: green** 模拟裁判翻牌。
5. **Stop virtual car** 锁定模拟停车。无窗口模式按Ctrl+C结束控制程序。
6. 要重新开始，先结束控制程序，再点击 **Reset position**，重新运行终端2命令。
   有窗口模式可按R重置并重新标定，但R本身不重置虚拟车的位置。

模拟器把麦克风背景固定为RMS=5，阈值为13，用按钮注入连续大声事件。
这验证的是起步通信和状态机，不验证实际电子音、麦克风电气接线或增益。

## 两台电脑分开运行

推荐模拟器和识别程序都运行在Jetson上，电脑只开网页。这样TCP控制端口默认
只监听Jetson本机；网页服务通过8765端口供局域网访问。
如需将模拟环境放到另一台电脑，显式指定 `--command-host 0.0.0.0`，并在控制程序
中修改 `--server` 和 `--simulator` 地址。不要把该测试服务暴露到公网。

## 记录与验收

`snapshots/closed-loop/simulation.jsonl` 记录每次采样的转向、速度档位、停止原因、
路线和虚拟UNO状态；退出时保存 `simulation-last.jpg`。

自动执行一个45秒闭环试跑：

```bash
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python sbc/sim_smoke.py \
  --model models/screen_yolo26n_v2_focus24.pt --seconds 45
```

该脚本使用独立的18765/18766端口，自动注入起步音，结束后关闭测试子进程。
输出 `summary.json`、`vehicle.json`、`runner.log` 和 `simulation.jsonl`。
**进程正常退出或车辆移动，不等于跑完整张地图通过。**

正式移植前应逐项验证：直线纠偏、曲线、不同时机的箭头记忆、两处分岔、红线前停车、
红灯等待/绿灯放行、徐行进入/退出、禁入避让、丢线、延迟和断线停车、完整终点逻辑。
保留失败案例，修复先放在模拟分支；整场通过后再将必要改动移入正式程序。

## 模型的限制

赛道比例暂按50像素/米，摄像头高0.30米、俯角0.32弧度，轴距默认0.26米，
巡航0.30m/s、徐行0.15m/s。速度、转向响应和几何均为假定值，必须与实车标定对齐。
网页可以调整速度和轴距。模拟只包含平面自行车运动，没有轮胎打滑、舵机虚位、ESC
启转滞后、惯性制动、真实曝光和镜头畸变。显示的D5/D6脉宽是计算值，不是实测输出。

Sim通过后也应按“架空确认方向 → 极低速验证 → 停车距离标定 → 完整赛道”的顺序
进行Sim-to-Real，不直接把仿真速度当作车辆实测速度。
