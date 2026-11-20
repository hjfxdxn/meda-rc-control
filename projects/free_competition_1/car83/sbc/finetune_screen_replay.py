"""Adapt the existing model to reviewed camera frames and compare frozen test sets."""
import hashlib
import json
import shutil
from pathlib import Path

import cv2
import torch
from ultralytics import YOLO

CLASSES = ['arrow_left', 'arrow_right', 'stop', 'traffic_red', 'traffic_green', 'slow', 'no_entry']
ROOT = Path.home() / 'car83-training-20261120'
DATA = ROOT / 'datasets'
SCREEN = DATA / 'screen_replay_reviewed_v1'
SYNTH = DATA / 'course_signs'
MIXED = DATA / 'screen_mixed_v1'
OUT = ROOT / 'screen_adaptation_v1'
BASELINE = DATA / 'models/map_yolo26n_10epoch.pt'


def config(root):
    path = root / 'data-local.yaml'
    path.write_text('path: ' + json.dumps(str(root)) + '\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n' + ''.join(f'  {i}: {name}\n' for i, name in enumerate(CLASSES)))
    return str(path)


def prepare():
    OUT.mkdir(exist_ok=False)
    seen = {}
    for split in ['train', 'val', 'test']:
        for image in (SCREEN / 'images' / split).glob('*.jpg'):
            digest = hashlib.sha256(image.read_bytes()).hexdigest()
            if digest in seen and seen[digest] != split:
                raise ValueError('Image leakage across splits')
            seen[digest] = split
            for line in (SCREEN / 'labels' / split / (image.stem + '.txt')).read_text().splitlines():
                c, x, y, w, h = map(float, line.split())
                assert c.is_integer() and 0 <= c < 7 and 0 < w <= 1 and 0 < h <= 1
                assert w / 2 <= x <= 1 - w / 2 and h / 2 <= y <= 1 - h / 2
    MIXED.mkdir(exist_ok=False)
    for split in ['train', 'val', 'test']:
        for folder in ['images', 'labels']:
            (MIXED / folder / split).mkdir(parents=True)
        sources = [(SYNTH, 1), (SCREEN, 4 if split == 'train' else 1)]
        for source, repeats in sources:
            for image in sorted((source / 'images' / split).glob('*')):
                if image.suffix.lower() not in ['.png', '.jpg']:
                    continue
                for repeat in range(repeats):
                    name = f'{source.name}_{repeat}_{image.stem}'
                    shutil.copy2(image, MIXED / 'images' / split / (name + image.suffix))
                    shutil.copy2(source / 'labels' / split / (image.stem + '.txt'), MIXED / 'labels' / split / (name + '.txt'))
    for root in [SCREEN, SYNTH, MIXED]:
        config(root)


def evaluate(weights, dataset, name):
    metrics = YOLO(str(weights)).val(data=config(dataset), split='test', imgsz=640,
                                    batch=4, device=0, workers=2, conf=0.001,
                                    project=str(OUT), name=name, plots=True)
    classes = {}
    for i, cls in enumerate(metrics.box.ap_class_index):
        classes[CLASSES[int(cls)]] = dict(zip(['precision', 'recall', 'mAP50', 'mAP50_95'], map(float, metrics.box.class_result(i))))
    return {'metrics': {k: float(v) for k, v in metrics.results_dict.items()}, 'per_class': classes}


def iou(a, b):
    intersection = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    return intersection / max(1e-9, (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - intersection)


def fixed_threshold(weights, name, dataset=None):
    dataset = SCREEN if dataset is None else dataset
    model = YOLO(str(weights))
    counts = {c: {'tp': 0, 'fp': 0, 'fn': 0} for c in CLASSES}
    records = []
    folder = OUT / name
    folder.mkdir()
    for image in sorted((dataset / 'images/test').glob('*')):
        if image.suffix.lower() not in ['.png', '.jpg']:
            continue
        height, width = cv2.imread(str(image)).shape[:2]
        gt = []
        for line in (dataset / 'labels/test' / (image.stem + '.txt')).read_text().splitlines():
            cls, x, y, w, h = map(float, line.split())
            gt.append((int(cls), [(x-w/2)*width, (y-h/2)*height, (x+w/2)*width, (y+h/2)*height]))
        result = model.predict(str(image), imgsz=640, conf=0.5, device=0, verbose=False)[0]
        used = set()
        predictions = []
        for p in sorted(result.boxes.data.cpu().tolist(), key=lambda p: -p[4]):
            cls = int(p[5]); candidates = [(iou(p[:4], box), i) for i, (c, box) in enumerate(gt) if c == cls and i not in used]
            overlap, match = max(candidates, default=(0, -1))
            hit = overlap >= 0.5
            counts[CLASSES[cls]]['tp' if hit else 'fp'] += 1
            if hit: used.add(match)
            predictions.append({'class': CLASSES[cls], 'box': p[:4], 'confidence': p[4], 'matched': hit})
        for i, (cls, _) in enumerate(gt):
            if i not in used: counts[CLASSES[cls]]['fn'] += 1
        cv2.imwrite(str(folder / image.name), result.plot())
        records.append({'image': image.name, 'ground_truth': gt, 'predictions': predictions})
    totals = {key: sum(c[key] for c in counts.values()) for key in ['tp', 'fp', 'fn']}
    totals['precision'] = totals['tp'] / max(1, totals['tp'] + totals['fp'])
    totals['recall'] = totals['tp'] / max(1, totals['tp'] + totals['fn'])
    report = {'confidence': 0.5, 'matching_iou': 0.5, 'totals': totals, 'per_class': counts, 'images': records}
    (OUT / (name + '.json')).write_text(json.dumps(report, indent=2))
    return report


def main():
    assert torch.cuda.is_available(), 'Jetson CUDA required'
    prepare()
    report = {'baseline': str(BASELINE), 'screen_dataset': str(SCREEN), 'screen_summary': json.loads((SCREEN / 'summary.json').read_text()),
              'limitations': 'Same-session monitor replay, repeated route, 21 held-out images / 20 objects. No left-arrow or green-light examples. Not real-course validation.',
              'training': {'epochs': 12, 'seed': 83, 'screen_train_repeats': 4, 'synthetic_train_images': 448, 'screen_unique_train_images': 34}}
    report['before_screen'] = evaluate(BASELINE, SCREEN, 'before_screen')
    report['before_synthetic'] = evaluate(BASELINE, SYNTH, 'before_synthetic')
    report['before_fixed'] = fixed_threshold(BASELINE, 'before_fixed')
    (OUT / 'comparison.json').write_text(json.dumps(report, indent=2))
    model = YOLO(str(BASELINE))
    model.train(data=config(MIXED), epochs=12, batch=4, imgsz=640, device=0, workers=2,
                seed=83, project=str(OUT), name='finetune', amp=True,
                optimizer='AdamW', lr0=0.0005, lrf=0.1, warmup_epochs=1,
                fliplr=0.0, flipud=0.0, degrees=0.0, mosaic=0.0, hsv_h=0.0,
                patience=12, plots=True)
    # Best checkpoint is selected using validation only. Test data never select an epoch.
    best = Path(model.trainer.best)
    report['after_screen'] = evaluate(best, SCREEN, 'after_screen')
    report['after_synthetic'] = evaluate(best, SYNTH, 'after_synthetic')
    report['after_fixed'] = fixed_threshold(best, 'after_fixed')
    target = OUT / 'screen_yolo26n_v1.pt'
    shutil.copy2(best, target)
    report['checkpoint'] = str(target)
    report['sha256'] = hashlib.sha256(target.read_bytes()).hexdigest()
    report['status'] = 'complete'
    (OUT / 'comparison.json').write_text(json.dumps(report, indent=2))
    print('SCREEN_ADAPTATION_COMPLETE', flush=True)


if __name__ == '__main__':
    main()
