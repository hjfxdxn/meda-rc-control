**English** · [简体中文](MAP_SIMULATOR_ZH.md)

# Map-based camera simulator

Open `sbc/trainning/map-camera.html`. Keep its helper JS files beside it. The page uses the user-confirmed green route from the school map, with a plan view and a camera view computed from the same geometry.

Route: start east, take the southeast diagonal at the upper fork, round the lower-right bend, travel northwest along the central diagonal, round the left bend, turn south at the lower arrow, then west to the goal. Both unused rectangular branches remain visible in the scene.

The route, road, stop lines and signs are fixed in world coordinates. Vehicle movement changes the camera position and heading. Controls adjust travel, speed, lateral offset, yaw and red/green light state. H shows the camera only. Playback is a viewpoint demonstration, not an AI controller; it does not implement stopping or sign obedience.

The seven original school sign images supplied by the user replace all generated artwork in this simulator. The model schema is now `arrow_left`, `arrow_right`, `stop`, `traffic_red`, `traffic_green`, `slow`, `no_entry`. Old eight-class checkpoints are incompatible and are deliberately rejected.

There is only one supplied slow-sign design. Both slow-zone boundary positions therefore use the same `slow` class. Do not train identical pictures as separate start/end classes. The controller must associate stable encounters with zone state; that behavior is not implemented here.

## Geometry assumptions

The image has no measured scale. The current scale is 0.02 m per map pixel, with an approximately 0.30 m camera height and 0.32 rad downward pitch. These are adjustable simulation assumptions, not measurements. Sign facing directions and physical heights are approximate. Preserve the official artwork aspect ratio. Calibrate all dimensions from the actual vehicle and course before relying on estimated distance.

## Dataset

Export creates `car83-map-signs.tar`: 448 training, 96 validation and 96 test PNGs with YOLO labels, a portable YAML and a seed/pose manifest. Frames are sampled along the confirmed route and balanced by target class, with small changes in camera pose and illumination.

The route contains no left turn sign. Left-class training variants use the original left-arrow image at an existing sign location; they are appearance augmentation, not alternate approved navigation instructions. No Japanese lettering is mirrored. Validation/test seeds are independent but share map and artwork, so synthetic validation does not measure generalization to real photographs.

Use `train_course_signs.py --dataset PATH --validate-only` before training. Then follow `YOLO_SETUP.md` in an isolated environment. Discard earlier generic-route synthetic archives for this task. Do not train on a mix of the old eight-class labels and the current seven-class labels.
