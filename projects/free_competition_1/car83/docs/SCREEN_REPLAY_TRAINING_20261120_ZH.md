[English](SCREEN_REPLAY_TRAINING_20261120.md) · **简体中文**

# 2026-11-20 · 屏幕回放实拍适配

Windows 外接摄像头录制三分钟，共 2681 帧，抽出 336 张 JPEG，筛选并标注 63 张。按时间段分组，避免相邻图跨集合。以下列出训练、验证、测试的独立帧数与目标数。

| 子集 | 独立帧 | 标注目标 | 帧区间 |
|---|---:|---:|---|
| 训练 | 34 | 32 | 3-123 |
| 验证 | 8 | 7 | 165-200 |
| 测试 | 21 | 20 | 210-335 |

从合成模型进行 12 轮适配。命令使用实验环境路径，原始视频与标注保存在本机。

```bash
cd ~/car83-training-20261120
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python -u \
  sbc/finetune_screen_replay.py > logs/screen_finetune_v1.log 2>&1
```

```bash
cd ~/car83-training-20261120/sbc
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python camera_preview.py \
  --live --camera 0 --output snapshots \
  --yolo-model ../screen_adaptation_v1/screen_yolo26n_v1.pt \
  --yolo-device 0 --yolo-conf 0.5
```

## 对比结果

| 评估 | 旧模型 | 适配模型 |
|---|---:|---:|
| Camera replay mAP50 | 65.80% | 96.49% |
| Camera replay mAP50-95 | 51.59% | 85.95% |
| Original synthetic mAP50 | 85.48% | 90.56% |
| Original synthetic mAP50-95 | 82.56% | 88.12% |

| 指标 | 旧模型 | 适配模型 |
|---|---:|---:|
| tp | 1 | 14 |
| fp | 0 | 1 |
| fn | 19 | 6 |
| precision | 100.00% | 93.33% |
| recall | 5.00% | 70.00% |

| 实拍测试类别 | 实例数 | 旧版 TP / FP / FN | 适配版 TP / FP / FN |
|---|---:|---|---|
| arrow_left | 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| arrow_right | 6 | 0 / 0 / 6 | 3 / 0 / 3 |
| stop | 3 | 0 / 0 / 3 | 3 / 0 / 0 |
| traffic_red | 1 | 0 / 0 / 1 | 1 / 1 / 0 |
| traffic_green | 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| slow | 5 | 1 / 0 / 4 | 2 / 0 / 3 |
| no_entry | 5 | 0 / 0 / 5 | 5 / 0 / 0 |

同一批屏幕图无法代表真实赛道。左箭头及绿灯缺少实拍样本。后续重点见[强化 24 轮](FOCUS24_TRAINING_20261120_ZH.md)。
