[English](KNOWN_DISTANCE_REPLAY.md) · **简体中文**

# 2026-12-04 · 已知距离离线回放

11 张 960×544 原图均有人工车头距离。YOLO 置信度至少 0.5，OpenCV 在方柱框中提取中央竖缝。用 11 m 和 6 m 拟合比例，另看 15、8、7 m 的误差。

| 实测车头间距 | 用途 | YOLO 框中心估计 | OpenCV 中缝估计 | 中缝有符号误差 |
| --- | --- | --- | --- | --- |
| 15 m | Scale check | 14.359 m | 14.668 m | -0.332 m |
| 11 m | Scale fit | 10.998 m | 11.040 m | +0.040 m |
| 8 m | Scale check | 7.992 m | 8.006 m | +0.006 m |
| 7 m | Scale check | 6.997 m | 6.976 m | -0.024 m |
| 6 m | Scale fit | 6.001 m | 5.978 m | -0.022 m |
| 5, 4, 3, 2 m | Invalid | No output | No output | Clipped pillars |
| 1, 0 m | Invalid | No output | No output | No complete detected pair |

中缝结果分别为 14.67、8.01、6.98 m，三张平均绝对误差约 12 cm。照片可能参与检测器训练，不能据此推断独立实车精度。5 m 及以内方柱被截断，无法可靠测距。画面中心方向不能代替航向。

## 本地复现

```bash
python predict_known_distances.py \
  --session captures/session_09d8d837b2d1 \
  --weights runs_real/pillar_real_v1/weights/best.pt \
  --output known_distance_predictions.json

python replay_known_distances.py \
  --predictions known_distance_predictions.json \
  --session captures/session_09d8d837b2d1 \
  --output known_distance_replay
```

保留原图、检测预览与误差记录在私有目录。不要外推盲区或把预测写成人工实测标签。
