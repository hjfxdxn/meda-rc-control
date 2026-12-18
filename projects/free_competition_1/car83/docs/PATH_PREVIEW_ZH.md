[English](PATH_PREVIEW.md) · **简体中文**

# 可见路线与预测虚线

OpenCV 从原先 15 条横截面扩展至 32 条，扫描至距连通域远端约三像素。绿色实线表示已观测的选定路径，虚线只供预览，不能当作转向证据。保留连通域选择、方向记忆、无指示分岔停车和丢线保护。

```bash
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python sbc/camera_preview.py \
  --live --camera 0 --output snapshots --prediction-px 80 \
  --yolo-model screen_adaptation_v2_focus24/screen_yolo26n_v2_focus24.pt \
  --yolo-device 0
```

## 横线与转向

遇到横向标记时，对照上、下游黑线判断连续性。用直线、弯道、左右分岔及横向标记回放，检查选中支路是否延伸，箭头消失后记忆是否仍有效。路线过期或证据不足时不应凭预测继续行驶。新版无彩色横线方案见[新赛道说明](REVISED_COURSE_ZH.md)。
