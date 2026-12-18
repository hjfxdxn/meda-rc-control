**English** · [简体中文](README_ZH.md)

> For the current Car 83 build, use the [unified firmware and launch guide](../car83_unified/README.md). Earlier settings apply only to their respective builds.

# Free competition 1 — Driving school

[Current Jetson entry point](car83/sbc/competition_run.py) · [Launch commands](../car83_unified/README.md#jetson-desktop-launch)

Official name: ライントレース教習場.

[Official rules](https://sites.google.com/edu.teu.ac.jp/applied-creative-mech2026/自由競技1).

## Rules

- Drive autonomously along black tape on white sheeting; start on an electronic sound.
- Stop completely before the red stop line at a stop sign. No fixed dwell duration is specified; judges assess the stop.
- Stop before a traffic light and resume after the judge changes its cardboard display from red to green.
- Obey the slow zone, approximately 10% of the course. Compliance is judged by a minimum traversal time, not yet numerically specified on the page.
- Select the indicated branch; incorrect branches rejoin but incur a penalty. Avoid no-entry roads.
- Start with 100 points; each sign violation costs 10. Score ranks first, then elapsed time. Among zero-score teams, signs passed determine ranking.
- The time limit is 10 minutes. Failure to finish scores zero. Two manual returns after leaving the course are allowed; the third departure disqualifies.
- Use Jetson Orin Nano 8GB and the designated microcontroller, with image-recognition AI. Jetson sends steering and speed requests; the microcontroller drives the servo and ESC. YOLO is not specifically mandated.
- The pre-event is listed for November 27, lesson 9, period 4, Lecture/Experiment Building room 101.

## Existing work and remaining work

[Car 83 implementation and manuals](car83/README.md) contain the previous line-following, learned arrow classification, direction memory, serial control and synthetic replay tests. Physical course acceptance remains pending.

In the early prototype, electronic starting, stop-sign handling, traffic lights, slow zones and no-entry routing still required integration and validation. The optional YOLO adapter now supplies arrow observations and displays all seven course-sign classes; a synthetic checkpoint has been trained on Jetson, while real-image accuracy and camera-to-control validation remain pending. See the [training record](car83/docs/YOLO_TRAINING_20261120.md). See [YOLO setup](car83/docs/YOLO_SETUP.md). Stopping at an undecided fork is a development policy, not an explicit competition rule.
