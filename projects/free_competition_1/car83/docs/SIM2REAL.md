**English** · [简体中文](SIM2REAL_ZH.md)

# Closed-loop simulation before vehicle testing

Simulation was paused on November 27 before a full successful run. Candidate logic was copied to separate hardware modules. Run without a physical camera or UNO. A virtual camera projects the course at 640×480. YOLO and OpenCV supply observations to the controller. A virtual UNO checks v2 packets, sequence and watchdog over TCP. A bicycle model updates the next frame.

## Two terminals

Start the server on loopback. Open http://127.0.0.1:8765 locally or use a private SSH tunnel. Do not expose the project directory.

~~~bash
cd ~/car83-sim-20261127
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python sbc/simulator_server.py --host 127.0.0.1
~~~

```bash
cd ~/car83-sim-20261127
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python sbc/competition_sim.py \
  --headless --yolo-model models/screen_yolo26n_v2_focus24.pt --yolo-device 0 \
  --server http://127.0.0.1:8765 --simulator 127.0.0.1:8766 \
  --output snapshots/closed-loop
```

Wait for sound readiness, trigger the simulated whistle and compare the orange trajectory, green path, steering, drive and D5/D6. Switch Signal to green only after stopping. Stop virtual car latches a stop. End the controller, reset position and restart. R alone does not reset position. Keep logs and inspect failures. Virtual speed, lighting and traction do not validate physical braking.
