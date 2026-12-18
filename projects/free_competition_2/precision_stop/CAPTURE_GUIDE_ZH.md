[English](CAPTURE_GUIDE.md) · **简体中文**

# 手动移动车辆：截图与实际距离标注

本工具只采集摄像头，不打开串口、不控制 UNO、电机或舵机。界面的暂停只暂停采集，不能让实际车辆停车。请手动停稳车辆再暂停；必要时按 T 重新取一张静止画面。

## 启动

关闭其他占用摄像头的程序。在 Jetson 远程图形桌面的终端执行：

```bash
cd /home/mech/free-competition2-20261204/precision_stop
PYTHONNOUSERSITE=1 /home/mech/miniconda3/envs/car83-yolo26/bin/python capture_distance.py \
  --camera 0 --interval 1 \
  --weights runs/detect/runs/pillar_bootstrap_24/weights/best.pt
```

需要显示图形窗口，因此不要直接在没有图形显示的普通 SSH 终端运行。省略 `--weights` 可只拍摄、不运行 YOLO。

## 操作

1. 将摄像头朝向终点，点击 **Start / Resume** 或按空格，开始每秒保存一张图。
2. 手动将车辆沿直线推向终点，不要用电机驱动。
3. 在测量位置手动停稳，点击 **Pause** 或按空格；程序保存并冻结该画面。
4. 测量**车头最前端到停车线**的实际距离，单位为米。在窗口直接输入，例如 `3.25`，按 Enter 或点击 **Save distance**。
5. 若暂停时车辆还在动，先停稳，再点击 **Retake** 或按 T 更新待标注画面。
6. 保存距离后，点击 **Start / Resume** 继续当前一轮。
7. 点击 **New run** 或按 R 创建新一轮，手动将车移回起点，再点击 Start。已有照片和标注不会被覆盖。
8. 点击 **Quit** 或按 Q 退出。未标注照片仍保留，但没有真实距离标签。

暂停画面的距离未保存时，程序阻止继续或新建一轮，避免误丢标注。已保存的距离不会自动应用到其他帧；没有测量的位置保持未知。

## 保存文件

程序启动时打印 `CAPTURE_DIRECTORY`。默认目录：

```text
captures/session_<unique_id>/
  run_001_frame_000001_raw.jpg
  run_001_frame_000001_preview.jpg
  frames.jsonl
  distances.jsonl
  events.jsonl
  config_snapshot.json
```

- `raw.jpg`：未画框的原始图像，可用于后续标注和训练。
- `preview.jpg`：带 YOLO 检测结果的图像（启用模型时）。
- `frames.jsonl`：帧编号、轮次、会话经过时间、文件名和模型输出。
- `distances.jsonl`：人工填写的真实距离，明确对应到单张图像。
- `events.jsonl`：新建轮次、替换未标注帧和退出等事件。

设备日期可能不正确，因此采用随机唯一会话编号和单调时钟经过时间。所有照片只保存在 Jetson 本地，不通过网页发布，不自动上传 GitHub。距离标签用于后续几何测距校验，不会自动成为 YOLO 的框标注。

建议先在 10 m、7 m、5 m、3 m、2 m、1 m 等位置采样；具体能否看到双柱取决于实际镜头视角。记录单柱可见或两柱出画面的情况也有价值，不要只保留识别成功的画面。
