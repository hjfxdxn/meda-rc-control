[English](C270_REFERENCE.md) · **简体中文**

# C270 公开内参参考

公开参考值为 fx = fy = 822.317 像素，cx = 319.495、cy = 242.502。config.c270-reference-640x480.json 仅用于观察，不替换 config.json。camera_calibrated 与 geometry_confirmed 均为 false，建议速度为零，camera_preview.py 不向 UNO 发包。

实拍分辨率为 960×544，与 640×480 宽高比不同。未经核对裁切、镜头和畸变，不可直接缩放公开参数。固定镜头后重新标定，使用独立实测图检验。当前双列棋盘图案不适用通用棋盘格 PnP 分支。

## Jetson 图形桌面预览

```bash
cd /home/mech/free-competition2-20261204/precision_stop
PYTHONNOUSERSITE=1 /home/mech/miniconda3/envs/car83-yolo26/bin/python camera_preview.py \
  --camera 0 \
  --config config.c270-reference-640x480.json \
  --weights runs_real/pillar_real_v1/weights/best.pt
```

仅比较画面与识别结果。另见[已知距离回放](KNOWN_DISTANCE_REPLAY_ZH.md)及[实测尺寸](../MEASUREMENTS_20261204_ZH.md)。
