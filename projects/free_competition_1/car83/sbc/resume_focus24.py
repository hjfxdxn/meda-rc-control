"""Resume the interrupted 24-epoch run and finish its original comparisons."""
from pathlib import Path
import fcntl
import hashlib
import json
import os
import shutil
import zipfile

import torch
from ultralytics import YOLO
import finetune_focus24 as run
import finetune_screen_replay as common


def durable_checkpoint(trainer):
    """Keep a second, atomically replaced checkpoint after each completed save."""
    folder = run.OUT / 'recovery'
    folder.mkdir(exist_ok=True)
    temporary = folder / 'last_completed.tmp'
    shutil.copyfile(trainer.last, temporary)
    with temporary.open('rb') as stream:
        os.fsync(stream.fileno())
    temporary.replace(folder / 'last_completed.pt')
    fd = os.open(folder, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def main():
    assert torch.cuda.is_available()
    common.OUT = run.OUT
    with (run.OUT / 'resume.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        last = run.OUT / 'finetune/weights/last.pt'
        with zipfile.ZipFile(last) as archive:
            assert archive.testzip() is None
        checkpoint = torch.load(last, map_location='cpu', weights_only=False)
        epoch = checkpoint['epoch']
        assert 0 <= epoch < 23 and checkpoint.get('optimizer') is not None
        assert checkpoint['train_args']['epochs'] == 24
        backup = run.OUT / f'pre_resume_epoch_{epoch+1}'
        backup.mkdir(exist_ok=False)
        for name in ['last.pt', 'best.pt']:
            shutil.copy2(last.parent / name, backup / name)
        shutil.copy2(run.OUT / 'finetune/results.csv', backup / 'results.csv')
        report = json.loads((run.OUT / 'comparison.json').read_text())
        report['resume'] = {'completed_epochs_at_restart': epoch+1, 'target_total_epochs': 24,
                            'checkpoint_sha256': hashlib.sha256(last.read_bytes()).hexdigest(),
                            'optimizer_restored': True, 'reason': 'Power loss',
                            'backup': str(backup)}
        (run.OUT / 'resume_metadata.json').write_text(json.dumps(report['resume'], indent=2))
        del checkpoint
        print(f'RESUMING_AFTER_EPOCH_{epoch+1}_TO_TOTAL_24', flush=True)
        model = YOLO(str(last))
        model.add_callback('on_model_save', durable_checkpoint)
        model.train(resume=True)
        best = Path(model.trainer.best)
        report['after_screen'] = common.evaluate(best, common.SCREEN, 'after_screen')
        report['after_synthetic'] = common.evaluate(best, common.SYNTH, 'after_synthetic')
        report['after_fixed'] = common.fixed_threshold(best, 'after_fixed')
        report['after_synthetic_fixed'] = common.fixed_threshold(best, 'after_synthetic_fixed', common.SYNTH)
        target = run.OUT / 'screen_yolo26n_v2_focus24.pt'
        shutil.copy2(best, target)
        report['checkpoint'] = str(target)
        report['sha256'] = hashlib.sha256(target.read_bytes()).hexdigest()
        report['status'] = 'complete'
        (run.OUT / 'comparison.json').write_text(json.dumps(report, indent=2))
        print('FOCUS24_COMPLETE', flush=True)


if __name__ == '__main__':
    main()
