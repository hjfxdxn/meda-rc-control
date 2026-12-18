[English](README.md) · **简体中文**

> 83 号车当前版本请看[统一固件与启动命令](../../car83_unified/README_ZH.md)。旧版参数和固件仅适用于对应版本。

# 精确停车程序与验证

当前实车入口 [precision_run.py](precision_run.py)。两套比赛共用统一固件。以下为开发记录和分项测试。

## 当前能力

- [12 月 11 日记录](SESSION_20261211_ZH.md) · [声音起步](SOUND_START_ZH.md) · [临时微调](AUTO_TRIM_ZH.md)。前进请求默认每秒保存一对原图与预览。停稳仍需人工核实。
- [实拍模型](RESULTS_20261204_ZH.md)由合成 24 轮和实拍 24 轮得到。[弱光](LOW_LIGHT_TRAINING_ZH.md)与[手机](PHONE_TRAINING_ZH.md)分别从同一基线追加 12 轮，未提高独立测试表现，保留原模型。
- [尺寸](../MEASUREMENTS_20261204_ZH.md)为柱中心距 2.10 m、车头偏移 0.09 m。[离线测距](KNOWN_DISTANCE_REPLAY_ZH.md)用中央中缝，近距离截断仍会提前停车。默认 8 m 减速、6 m 停车。未验证最终停车精度。
- [采集程序](DRIVE_CAPTURE_ZH.md)用独立 cap2/ccap2，不能与比赛协议混用。

## 只观察

```bash
PYTHONNOUSERSITE=1 /home/mech/miniconda3/envs/car83-yolo26/bin/python camera_preview.py   --camera 0 --config config.c270-reference-640x480.json   --weights runs_real/pillar_real_v1/weights/best.pt
```

Q 退出。无窗口可加 --headless。preview/latest.jpg 和 preview/status.json 仅本地保存。此命令不打开串口。[640×480 参考内参](C270_REFERENCE_ZH.md)未在 960×544 实拍上验证，建议速度为零。

## 模拟与训练

```bash
python generate_dataset.py --output dataset
python train.py --weights /path/to/yolo26n.pt --epochs 24
python serve_sim.py --port 8873
```

同机打开 http://127.0.0.1:8873，仅提供 index.html 和 config.json。模拟器演示参考几何。train_real.py 需要本地照片、人工标签和初始权重，不覆盖旧实验。

## 测试

```bash
python -m unittest discover -s . -p 'test_*.py'
```

中缝测试依赖 OpenCV 和 NumPy。主机测试不能验证动力。照片、权重、数据集、微调文件和设备日志留在本地。无需升级系统或改课程环境。
