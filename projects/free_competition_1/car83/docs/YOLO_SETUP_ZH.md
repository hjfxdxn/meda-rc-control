[English](YOLO_SETUP.md) · **简体中文**

# YOLO26n 标志检测配置

[当前模型](../models/README_ZH.md)依次经历合成、屏幕实拍与重点强化。使用七类，顺序与训练配置保持一致。OpenCV 负责黑线和路径，检测器提供标志观测。旧版预览不代表所有交通规则已执行。

## 独立环境和训练

复制现有环境，不更改 base、公共 yolo 或 JetPack。核对 PyTorch、CUDA 和模型路径。

```sh
yolo detect train model=yolo26n.pt data=course_signs.yaml imgsz=640 epochs=100 batch=8 fliplr=0 flipud=0 hsv_h=0 project=runs/course_signs name=yolo26n
yolo detect val model=runs/course_signs/yolo26n/weights/best.pt data=course_signs.yaml split=test
```

```sh
python3 camera_preview.py --live --camera 0 --output snapshots --yolo-model models/course-signs.pt --yolo-device 0
```

## 预览与离线回归

```sh
yolo export model=models/course-signs.pt format=engine imgsz=640 half=True device=0
```

```sh
python3 check_race.py
python3 -m unittest test_yolo_signs.py
```

检查左右箭头、停止、红绿灯、徐行和禁入，记录误检和漏检。不要对左右方向做未同步改标签的镜像增强。实车前需独立验证。
