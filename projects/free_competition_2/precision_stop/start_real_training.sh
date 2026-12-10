#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONNOUSERSITE=1
printf 'TRAINING\n' > real_training.status
trap 'printf "FAILED\n" > real_training.status' ERR
/home/mech/miniconda3/envs/car83-yolo26/bin/python train_real.py
printf 'COMPLETE\n' > real_training.status
