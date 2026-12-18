[English](MAP_SIMULATOR.md) · **简体中文**

# 地图投影摄像头模拟器

打开 [map-camera.html](../sbc/trainning/map-camera.html)，保留相邻脚本。俯视图与摄像头共用世界坐标。车辆从上方朝右，在上岔路沿斜线向右下，绕右侧弯道再向左上返回，经左弯进入下方支路。未选择的支路仍显示。

可调进度、速度、横向偏移、偏航及灯色，H 切换纯摄像头。播放只演示视角，不会自动遵守标志。几何尺度与安装姿态为模拟假设。

使用学校七张原图。类别为 arrow_left、arrow_right、stop、traffic_red、traffic_green、slow、no_entry。徐行起终点同类，由控制逻辑区分。左转替换仅用于训练。导出后检查标签，旧八类权重不可混用。
