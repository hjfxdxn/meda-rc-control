[English](SYNTHETIC_TRAINING.md) · **简体中文**

# 历史合成训练方案

**旧八类示例已停用。** 当前七类训练请用[地图模拟器](MAP_SIMULATOR_ZH.md)和学校原图。以下保留旧实验复现命令，勿将八类结果用于现版检测器。

先核对 Jetson 的 L4T、Python、CUDA、PyTorch 和剩余空间。使用独立环境，保留课程 base 与 yolo 环境。检查类别顺序及数据切分，避免覆盖已有实验。

```bash
conda create -n car83-yolo26 --clone yolo
conda activate car83-yolo26
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())"
python -c "import ultralytics; print(ultralytics.__version__)"
python train_course_signs.py --dataset datasets/course_signs --validate-only
python train_course_signs.py --dataset datasets/course_signs --epochs 1 --batch 2
python train_course_signs.py --dataset datasets/course_signs --epochs 30 --batch 4
```

合成验证只说明模拟图表现。实车前需另用真实相机图像检查漏检和误检。
