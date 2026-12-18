"""Bounded asynchronous photo recorder; predictions are never ground-truth labels."""
import shutil
import copy
import json
import queue
import threading
import uuid
from pathlib import Path

class DrivePhotos:
    def __init__(self,root):
        self.path=Path(root)/('session_'+uuid.uuid4().hex[:12])
        self.pending=queue.Queue(maxsize=3);self.closed=threading.Event()
        self.saved=0;self.dropped=0;self.error=None;self.index=0
        self.worker=threading.Thread(target=self._work,name='race-photo-writer',daemon=True)
        self.worker.start()

    def submit(self,raw,marked,metadata):
        if self.closed.is_set():return False
        if self.error:return False
        # A bounded queue prevents disk delays from holding up vehicle control.
        # Reserve one position for the last frame, even during disk congestion.
        if self.pending.qsize()>=2 and metadata.get('kind')!='stop_transition':
            self.dropped+=1
            return False
        job=(raw.copy(),marked.copy(),copy.deepcopy(metadata))
        try:self.pending.put_nowait(job);return True
        except queue.Full:self.dropped+=1;return False

    def _write(self,job):
        import cv2
        if not self.index:
            self.path.mkdir(parents=True,exist_ok=False)
        if shutil.disk_usage(self.path).free < 256*1024*1024:
            raise OSError('Recording disabled: less than 256 MiB free')
        raw,marked,meta=job;self.index+=1
        stem=f'frame_{self.index:06d}'
        files={}
        created=[]
        try:
            for suffix,frame in [('raw',raw),('preview',marked)]:
                name=f'{stem}_{suffix}.jpg';target=self.path/name
                ok,encoded=cv2.imencode('.jpg',frame,[cv2.IMWRITE_JPEG_QUALITY,95])
                if not ok:raise OSError('JPEG encoding failed')
                temporary=target.with_suffix('.tmp')
                with temporary.open('xb') as stream:
                    created.append(temporary)
                    stream.write(encoded.tobytes())
                temporary.replace(target);created.append(target);files[suffix+'_image']=name
            record={'id':stem,**files,'width':raw.shape[1],'height':raw.shape[0],
                    'distance_m':None,'label_source':'unlabelled',
                    'note':'Use raw_image for annotation. Estimated distances and model boxes are not ground truth.',
                    'metadata':meta}
            with (self.path/'frames.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(record)+'\n')
        except Exception:
            for item in created:
                item.unlink(missing_ok=True)
            raise
        self.saved+=1

    def _work(self):
        try:
            while not self.closed.is_set() or not self.pending.empty():
                try:job=self.pending.get(timeout=.1)
                except queue.Empty:continue
                try:self._write(job)
                finally:self.pending.task_done()
        except Exception as exc:
            self.error=f'Photo recorder failed: {exc}'
        finally:
            if self.index or self.error:
                try:
                    (self.path/'capture_status.json').write_text(json.dumps(self.status(),indent=2),encoding='utf-8')
                except OSError as exc:
                    self.error=self.error or str(exc)
            if self.error:
                print('PHOTO_WARNING',self.error,flush=True)

    def status(self):
        return {'directory':str(self.path),'saved':self.saved,'dropped':self.dropped,
                'queued':self.pending.qsize(),'error':self.error}

    def close(self):
        self.closed.set();self.worker.join(timeout=5)
        if self.worker.is_alive():self.error='Photo writer did not finish within 5 seconds'
        return self.status()

class RacePhotos:
    """One session per sound start. Only the background worker touches storage."""
    def __init__(self, root, interval):
        self.root = root
        self.interval = interval
        self.writer = DrivePhotos(root)
        self.retired = []
        self.active = False
        self.moving = False
        self.next_due = 0
        self.last = None

    def status(self):
        return self.writer.status()

    def update(self, now, raw, preview, meta, *, running, moving, terminal=False):
        if self.writer.closed.is_set() or self.writer.error:
            return
        if not self.active and not running:
            return
        first = not self.active
        self.active = True
        self.last = (raw, preview, meta)
        if terminal or not running:
            self.finish(meta['reason'])
            return
        if first or moving != self.moving or (moving and now >= self.next_due):
            kind = ('sound_start' if first else 'pause' if not moving else
                    'resume' if not self.moving else 'running_interval')
            self.writer.submit(raw, preview, dict(meta, kind=kind))
            self.next_due = now + self.interval
        self.moving = moving

    def finish(self, reason):
        if self.active:
            raw, preview, meta = self.last
            self.writer.submit(raw, preview, dict(meta, kind='stop_transition', stop_reason=reason))
            self.active = False
            self.last = None
        # No join on the control path. Drain and write the summary asynchronously.
        self.writer.closed.set()

    def reset(self):
        self.finish('RESET')
        self.retired = [w for w in self.retired if w.worker.is_alive()]
        if self.writer.worker.is_alive():
            self.retired.append(self.writer)
        if len(self.retired) >= 2:
            return
        self.writer = DrivePhotos(self.root)
        self.moving = False

    def close(self):
        self.finish('EXIT_OR_CAMERA_LOSS')
        for w in self.retired:
            w.close()
        return self.writer.close()
