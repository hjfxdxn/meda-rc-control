[English](FOCUS24_TRAINING_20261120.md) · **简体中文**

# 2026-11-20 · 重点强化 24 轮

从屏幕实拍适配版 v1 继续训练。保留合成数据，提高左箭头及实拍右转、徐行的采样权重。重复采样不增加独立样本量。断电后 resume_focus24.py 先备份检查点与 CSV，再从 last.pt 恢复优化器和 EMA，保留第 1 轮，继续第 2–24 轮。进程锁防止重复训练，每轮原子更新 recovery/last_completed.pt。最佳权重由验证集选择。以下分别查看日志和运行无串口预览。

```bash
tail -f ~/car83-training-20261120/logs/focus24_resume.log
tail -n 2 ~/car83-training-20261120/screen_adaptation_v2_focus24/finetune/results.csv
```

```bash
cd ~/car83-training-20261120/sbc
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python camera_preview.py \
  --live --camera 0 --output snapshots \
  --yolo-model ../screen_adaptation_v2_focus24/screen_yolo26n_v2_focus24.pt \
  --yolo-device 0 --yolo-conf 0.5
```

## 回归比较

| 数据集与指标 | 原版 v1 | 强化版 v2 |
|---|---:|---:|
| Camera replay mAP50 | 96.49% | 97.56% |
| Camera replay mAP50-95 | 85.95% | 87.51% |
| Synthetic mAP50 | 90.56% | 96.63% |
| Synthetic mAP50-95 | 88.12% | 96.13% |

| 类别 | 实例数 | v1 TP / FP / FN | v2 TP / FP / FN |
|---|---:|---|---|
| arrow_left | 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| arrow_right | 6 | 3 / 0 / 3 | 6 / 1 / 0 |
| stop | 3 | 3 / 0 / 0 | 3 / 0 / 0 |
| traffic_red | 1 | 1 / 1 / 0 | 1 / 1 / 0 |
| traffic_green | 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| slow | 5 | 2 / 0 / 3 | 5 / 1 / 0 |
| no_entry | 5 | 5 / 0 / 0 | 4 / 1 / 1 |

| 总计 | v1 | v2 |
|---|---:|---:|
| tp | 14 | 19 |
| fp | 1 | 4 |
| fn | 6 | 1 |
| precision | 93.33% | 82.61% |
| recall | 70.00% | 95.00% |

| 类别 | 实例数 | v1 TP / FP / FN | v2 TP / FP / FN |
|---|---:|---|---|
| arrow_left | 15 | 12 / 7 / 3 | 14 / 1 / 1 |
| arrow_right | 29 | 22 / 6 / 7 | 24 / 1 / 5 |
| slow | 82 | 76 / 9 / 6 | 76 / 3 / 6 |

TP、FP、FN 分别为正确检出、误检、漏检。置信度 0.5 时右转 3/6 提升至 6/6，徐行 2/5 提升至 5/5。仍有四次重复误检和一次禁入漏检。复用回放集无法验证实车泛化，左转和绿灯还需独立实拍。
