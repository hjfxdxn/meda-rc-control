[English](YOLO_TRAINING_20261120.md) · **简体中文**

# 2026-11-20 · Jetson 合成训练

Jetson Orin Nano 8GB，Ubuntu 22.04.5，L4T R36.4.4。使用独立 car83-yolo26 环境。设备日期与操作日期不一致，未修改系统。七类任务先训练 10 轮。

```bash
cd ~/car83-training-20261120
PYTHONNOUSERSITE=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 \
  ~/miniconda3/envs/car83-yolo26/bin/python sbc/train_course_signs.py \
  --dataset datasets/course_signs --model yolo26n.pt \
  --epochs 10 --batch 4 --workers 2 --amp --name map_yolo26n_10epoch
```

## 独立合成测试

| 指标 | 数值 |
|---|---:|
| Precision | 0.7401 |
| Recall | 0.7586 |
| mAP50 | 0.8548 |
| mAP50-95 | 0.8256 |

保留最佳权重、训练曲线及实验参数。此阶段仅评价合成图，后续见[屏幕实拍适配](SCREEN_REPLAY_TRAINING_20261120_ZH.md)。

## 无车辆指令预览

```bash
cd ~/car83-training-20261120/sbc
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python camera_preview.py \
  --live --camera 0 --output snapshots \
  --yolo-model ../datasets/models/map_yolo26n_10epoch.pt --yolo-device 0
```
