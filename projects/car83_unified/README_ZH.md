[English](README.md) · **简体中文**

[Windows 网页监控与待验证事项](WEB_ZH.md)

# 83 号车双项目控制器 · 2026-12-18

使用 Arduino UNO R4 WiFi 编译 [car83_unified.ino](car83_unified.ino)，保留两个头文件。当天已部署两套 Jetson 程序及统一固件。切换比赛只需停止并退出上一个程序。旧版独立固件仍保留。烧录前断开电机动力，先架空驱动轮检查中立、方向、转向限位和看门狗。车上未安装实体急停开关。

## Jetson 桌面启动

在远程桌面终端中选择一组 Bash 命令。**声音可能触发实际行驶**，先核对摄像头、串口及周围环境。等待 `WAIT_SOUND` 后再吹哨。空格请求停车，R 重置，重置后按 A 重新准备，Q 退出。每次运行均打印独立保存目录。

### ① 巡线教习场

~~~bash
cd ~/car83-competition-20261127 || exit 1
mkdir -p race_logs
RUN_DIR=$(mktemp -d "$PWD/race_logs/run_XXXXXX") || exit 1
echo "$RUN_DIR"
PYTHONNOUSERSITE=1 OPENCV_FOR_THREADS_NUM=1 OPENBLAS_NUM_THREADS=1 ~/miniconda3/envs/car83-yolo26/bin/python -u sbc/competition_run.py --camera 0 --yolo-model models/screen_yolo26n_v2_focus24.pt --yolo-device 0 --drive --unified --serial-port /dev/ttyACM0 --photo-interval 1 --output "$RUN_DIR" 2>&1 | tee "$RUN_DIR/console.log"
~~~

### ② 精确停车与临时直行微调

未标定红线测距和制动前，本测试保留 6 m 停车阈值。

~~~bash
cd ~/free-competition2-20261204/precision_stop || exit 1
mkdir -p precision_logs
RUN_DIR=$(mktemp -d "$PWD/precision_logs/run_XXXXXX") || exit 1
echo "$RUN_DIR"
PYTHONNOUSERSITE=1 OPENCV_FOR_THREADS_NUM=1 OPENBLAS_NUM_THREADS=1 ~/miniconda3/envs/car83-yolo26/bin/python -u precision_run.py --weights runs_real/pillar_real_v1/weights/best.pt --camera 0 --drive --serial /dev/ttyACM0 --experimental-ranging --auto-trim --backlash-us 8 --photo-interval 1 --output "$RUN_DIR" 2>&1 | tee "$RUN_DIR/console.log"
~~~

## 模式与通信

中立 RESET 选择协议。在标定、等哨或行驶中收到 RESET 会先停止当前会话，主机握手时会重试。其他模式的数据包不能维持行驶。串口只供一个进程使用。

| 项目 | 指令 / 回报 | D5 转向 | D6 电调 | 限时 |
|---|---|---|---|---|
| 巡线，必须带 --unified | v3 / car3 | 请求 −25 至 +25，对应 1150 / 1822 / 1950 µs | 1515 / 1615 µs | 600 秒 |
| 精确停车 | ps1 / pstop1 | 1822 µs，最多偏移 80 µs | 1515 / 1615 / 1765 µs | 15 秒 |

请求角度是控制量，实际轮角需要测量。统一固件拒绝倒车。新版巡线主机连接旧 v2 时仅允许中立和一档，不能使用原 2015 µs 二档。旧 ps1 板可配合停车主机，但缺少统一固件的独立限时。

两个项目仅判断交流 RMS。用 60 个窗口估算背景，阈值为 `max(10, 背景 × 1.5, 背景 + 8)`。连续 3 个窗口低于阈值后等待声音，1 个窗口达到或超过阈值即进入 RUNNING。每窗 500 个样本，约 50 ms。喊声、碰撞或其他噪声也可能发车，先断开电机动力测试。350 ms 无有效命令即请求中立，仍需实测滑行距离。

## 巡线检查

从 free_competition_1/car83/sbc 运行，按实际位置提供模型。以下为观察模式，F 模拟起步，无 USB 控制。

~~~bash
python competition_run.py --camera 0 --yolo-model models/screen_yolo26n_v2_focus24.pt
~~~

实车使用上方完整命令。默认经过两处分岔后查找单条横向黑色终止线，线后应为白底。按实物核对并调整 --finish-forks。首次候选立即中立，连续两帧确认后锁停，仍可能漏检。无需彩色横线。

进入 RUNNING 后开始比赛计时。一时停止标志的通过判断依赖历史请求与前进 PWM 回报，无法替代里程计。稳定看到近处徐行标志后进入慢速，第二次确认通过后退出，漏检会影响区间判断。

## 精确停车标定

在 free_competition_2/precision_stop 下使用保留的原模型，无串口观察命令如下。

~~~bash
python precision_run.py --camera 0 --weights runs_real/pillar_real_v1/weights/best.pt
~~~

固定 C270n，停车按 S 保存 960×544 原图。镜头位置、俯仰、裁切及分辨率保持不变。CSV 表头为 image,bumper_m，路径相对 CSV，距离从车头量到红线近边，不再扣除相机偏移。至少测四个距离，覆盖 6 m 以外的重叠区和预定最近停车点，非线性区增加采样。

~~~bash
python calibrate_finish.py --help
~~~

指定 CSV 和未使用的输出路径，输入一档最高实测速度（m/s）、采集及处理等最坏总延迟（含看门狗余量，至少 0.35 秒）、回中后最大滑行距离、正安全余量、允许的双柱与红线测距差及柱面到红线的有符号距离（向远处为正），距离单位为米。停车阈值为滑行距离加最高速度乘延迟，再加余量。使用比赛电池及路面实测，并用独立图像验证插值、红线近边及两种测距的一致性。工具生成禁用草稿，确认后方可设置 verified 为 true。

--auto-trim 只在一档试探临时中位。标定模式改用 --finish-profile finish_profile.json 及实测确认的 steering_trim.json。保持一档，连续三帧一致且接近居中才切换红线，随后使用已确认的直行值。测距丢失、冲突、延迟过大或超时均停车。若双柱消失前无法确认红线，提前停车。禁止在盲区外推。低速时 15 秒可能无法完成全程。

## 自动保存照片

每套程序旁保留 drive_photos.py。实车首次收到新鲜 RUNNING 回报即拍照，前进请求期间默认每秒一组。等待、标定、模拟时不拍。--photo-interval 0.5 表示每秒两组，最短 0.2 秒，--no-photos 可关闭。临停和恢复保留过渡帧，终止、失联、手动停车、重置或退出时处理剩余队列。退出或相机故障使用最后可用帧。停车照片只记录命令切换。

每次重新发车在输出目录下新建 `photos/session_<id>/`。同编号原图用于标注，预览图用于检查。frames.jsonl 记录已保存的配对，capture_status.json 记录保存、丢弃及错误数量。后台压缩写入，普通队列两位，停车帧另留一位。繁忙时丢弃多余样本。写盘失败或空间低于 256 MiB 会报告 PHOTO_WARNING。等汇总写完再断电。

## 验证范围

Arduino Renesas UNO 核心 1.5.3 编译通过。本地巡线 50 项、停车 35 项测试通过。两个模式各收到 32 条 DISARMED 回报，D5 1822 µs、D6 1515 µs。部署时未接摄像头，未进行动力测试。手机回放 34 帧中，0 秒和 25–32 秒出现横线候选，包含起点线。实哨、制动、全程完赛及不过线均待验证。
