#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONNOUSERSITE=1
PY=/home/mech/miniconda3/envs/car83-yolo26/bin/python
printf 'GENERATING\n' > training.status
trap 'printf "FAILED\n" > training.status' ERR
"$PY" generate_dataset.py --output dataset
printf 'TRAINING\n' > training.status
"$PY" train.py --weights /home/mech/car83-training-20261120/yolo26n.pt --epochs 24
printf 'COMPLETE\n' > training.status
