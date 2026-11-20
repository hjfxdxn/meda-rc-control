"""Run 24 additional epochs emphasizing left/right arrows and slow signs."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import sys

import torch
from ultralytics import YOLO
import finetune_screen_replay as common

ROOT = common.ROOT
OUT = ROOT / 'screen_adaptation_v2_focus24'
MIXED = common.DATA / 'screen_mixed_v2_focus24'
BASELINE = ROOT / 'screen_adaptation_v1/screen_yolo26n_v1.pt'


def prepare():
    OUT.mkdir(exist_ok=False)
    MIXED.mkdir(exist_ok=False)
    hashes = {}
    manifest = []
    counts = {split: Counter() for split in ['train', 'val', 'test']}
    for split in counts:
        for folder in ['images', 'labels']:
            (MIXED / folder / split).mkdir(parents=True)
        for source in [common.SYNTH, common.SCREEN]:
            for image in sorted((source / 'images' / split).glob('*')):
                if image.suffix.lower() not in ['.png', '.jpg']:
                    continue
                label = source / 'labels' / split / (image.stem + '.txt')
                rows = [row.split() for row in label.read_text().splitlines() if row.strip()]
                classes = {int(row[0]) for row in rows}
                for row in rows:
                    assert len(row) == 5
                    c = int(row[0]); x, y, w, h = map(float, row[1:])
                    assert 0 <= c < 7 and 0 < w <= 1 and 0 < h <= 1
                    assert w/2-1e-5 <= x <= 1-w/2+1e-5 and h/2-1e-5 <= y <= 1-h/2+1e-5
                digest = hashlib.sha256(image.read_bytes()).hexdigest()
                assert digest not in hashes or hashes[digest] == split, 'Cross-split exact duplicate'
                hashes[digest] = split
                repeats = 1
                if split == 'train':
                    if source == common.SYNTH:
                        repeats = 2 if 0 in classes else 1
                    else:
                        repeats = 8 if classes & {0, 1, 5} else 4
                manifest.append({'source': str(image), 'sha256': digest, 'split': split,
                                 'classes': sorted(classes), 'repeats': repeats})
                counts[split]['unique_images'] += 1
                counts[split]['sampled_images'] += repeats
                for row in rows:
                    counts[split][common.CLASSES[int(row[0])]] += repeats
                for repeat in range(repeats):
                    stem = f'{source.name}_{repeat}_{image.stem}'
                    shutil.copy2(image, MIXED / 'images' / split / (stem + image.suffix))
                    shutil.copy2(label, MIXED / 'labels' / split / (stem + '.txt'))
    (OUT / 'dataset_manifest.json').write_text(json.dumps(manifest, indent=2))
    (OUT / 'dataset_summary.json').write_text(json.dumps(counts, indent=2))
    common.config(MIXED)
    return counts


def main():
    assert Path(sys.prefix).name == 'car83-yolo26', 'Use the private training environment'
    assert torch.cuda.is_available()
    assert BASELINE.is_file()
    common.OUT = OUT
    counts = prepare()
    report = {'status': 'running', 'baseline': str(BASELINE),
              'baseline_sha256': hashlib.sha256(BASELINE.read_bytes()).hexdigest(),
              'dataset_summary': counts,
              'training': {'epochs': 24, 'batch': 8, 'imgsz': 640, 'seed': 83,
                           'optimizer': 'AdamW', 'lr0': 0.0002,
                           'synthetic_left_repeats': 2, 'camera_focus_repeats': 8, 'camera_other_repeats': 4},
              'limitations': 'Reused regression tests influenced the focus-class choice. Same-session screen replay is correlated; no real-camera left-arrow or green-light test data. No new independent test set.'}
    report['before_screen'] = common.evaluate(BASELINE, common.SCREEN, 'before_screen')
    report['before_synthetic'] = common.evaluate(BASELINE, common.SYNTH, 'before_synthetic')
    report['before_fixed'] = common.fixed_threshold(BASELINE, 'before_fixed')
    report['before_synthetic_fixed'] = common.fixed_threshold(BASELINE, 'before_synthetic_fixed', common.SYNTH)
    (OUT / 'comparison.json').write_text(json.dumps(report, indent=2))
    model = YOLO(str(BASELINE))
    model.train(data=common.config(MIXED), epochs=24, batch=8, imgsz=640, device=0,
                workers=2, seed=83, project=str(OUT), name='finetune', amp=True,
                optimizer='AdamW', lr0=0.0002, lrf=0.1, warmup_epochs=1,
                warmup_bias_lr=0.0002, fliplr=0.0, flipud=0.0, degrees=0.0,
                mosaic=0.0, hsv_h=0.0, scale=0.25, translate=0.05,
                patience=0, plots=True)
    # Validation alone selects the checkpoint; run the full requested 24 epochs.
    best = Path(model.trainer.best)
    report['after_screen'] = common.evaluate(best, common.SCREEN, 'after_screen')
    report['after_synthetic'] = common.evaluate(best, common.SYNTH, 'after_synthetic')
    report['after_fixed'] = common.fixed_threshold(best, 'after_fixed')
    report['after_synthetic_fixed'] = common.fixed_threshold(best, 'after_synthetic_fixed', common.SYNTH)
    target = OUT / 'screen_yolo26n_v2_focus24.pt'
    shutil.copy2(best, target)
    report['checkpoint'] = str(target)
    report['sha256'] = hashlib.sha256(target.read_bytes()).hexdigest()
    report['status'] = 'complete'
    (OUT / 'comparison.json').write_text(json.dumps(report, indent=2))
    print('FOCUS24_COMPLETE', flush=True)


if __name__ == '__main__':
    main()
