"""Bounded asynchronous photo recorder; predictions are never ground-truth labels."""
import copy
import json
import queue
import threading
import uuid
from pathlib import Path

class DrivePhotos:
    def __init__(self,root):
        self.path=Path(root)/('session_'+uuid.uuid4().hex[:12])
        self.path.mkdir(parents=True,exist_ok=False)
        self.pending=queue.Queue(maxsize=2);self.closed=threading.Event()
        self.saved=0;self.dropped=0;self.error=None;self.index=0
        self.worker=threading.Thread(target=self._work,name='precision-photo-writer',daemon=True)
        self.worker.start()

    def submit(self,raw,marked,metadata):
        if self.closed.is_set():return False
        if self.error:raise OSError(self.error)
        # A bounded queue prevents disk delays from holding up vehicle control.
        if self.pending.full():self.dropped+=1;return False
        job=(raw.copy(),marked.copy(),copy.deepcopy(metadata))
        try:self.pending.put_nowait(job);return True
        except queue.Full:self.dropped+=1;return False

    def _write(self,job):
        import cv2
        raw,marked,meta=job;self.index+=1
        stem=f'frame_{self.index:06d}'
        files={}
        for suffix,frame in [('raw',raw),('preview',marked)]:
            name=f'{stem}_{suffix}.jpg';target=self.path/name
            ok,encoded=cv2.imencode('.jpg',frame,[cv2.IMWRITE_JPEG_QUALITY,95])
            if not ok:raise OSError('JPEG encoding failed')
            temporary=target.with_suffix('.tmp')
            with temporary.open('xb') as stream:stream.write(encoded.tobytes())
            temporary.replace(target);files[suffix+'_image']=name
        record={'id':stem,**files,'width':raw.shape[1],'height':raw.shape[0],
                'distance_m':None,'label_source':'unlabelled',
                'note':'Use raw_image for annotation. Estimated distances and model boxes are not ground truth.',
                'metadata':meta}
        with (self.path/'frames.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(record)+'\n')
        self.saved+=1

    def _work(self):
        try:
            while not self.closed.is_set() or not self.pending.empty():
                try:job=self.pending.get(timeout=.1)
                except queue.Empty:continue
                try:self._write(job)
                finally:self.pending.task_done()
        except Exception as exc:self.error=f'Photo recorder failed: {exc}'

    def status(self):
        return {'directory':str(self.path),'saved':self.saved,'dropped':self.dropped,
                'queued':self.pending.qsize(),'error':self.error}

    def close(self):
        self.closed.set();self.worker.join(timeout=5)
        if self.worker.is_alive():self.error='Photo writer did not finish within 5 seconds'
        (self.path/'capture_status.json').write_text(json.dumps(self.status(),indent=2),encoding='utf-8')
        return self.status()
