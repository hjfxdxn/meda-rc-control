[English](MEASUREMENTS_20261204.md) · **简体中文**

# 2026-12-04 · 赛道和方柱实测

起点到终点 15 m，棋盘格 25 × 25 cm，方柱正面宽 50 cm、实高 126 cm。两柱**内侧净空 160 cm**，替代早先 150 cm 记录。中心距为 160 + 25 + 25 = 210 cm。摄像头在车头后方 9 cm。

| 项目 | 数值 | 状态 |
| --- | --- | --- |
| Start-to-finish-line distance | 15.00 m | 实测确认 |
| Black and white square dimensions | 0.25 x 0.25 m | 实测确认 |
| Pillar front width | 0.50 m | 实测确认 |
| Overall pillar height | 1.26 m | 实测确认 |
| Printed grid | 2 columns x 5 rows | Inferred from dimensions and captured face |
| Printed pattern height | 1.25 m | Derived from five 0.25 m squares |
| Extra overall height | 0.01 m | Location relative to pattern not confirmed |
| Clear spacing between inner pillar faces | 1.60 m | User corrected from 1.50 m |
| Pillar center spacing | 2.10 m | 1.60 + 0.25 + 0.25 m |
| Camera-to-front longitudinal offset | 0.09 m | User confirmed; camera behind the vehicle front |
| Camera model | Logitech C270n | 实测确认 |
| Camera USB identity | 046d:0825, Logitech Webcam C270 | Read on Jetson |
| Historical raw capture size | 960 x 544 | Verified from raw JPEGs and V4L2; requested 960 x 540 |
| Public reference profile | 640 x 480 | Native capture verified; per-device ranging accuracy not validated |
| Camera intrinsics | Unknown | Calibration pending |

几何测距用中心距 2.10 m，不能混用净空。若先得到光心到柱面的纵向距离，应按停车线相对柱面的偏移修正，再扣 0.09 m。直接以车头到线距离标定时不要重复扣除。赛前核对线位、镜头姿态和分辨率。两柱截断时不得沿用旧距离。
