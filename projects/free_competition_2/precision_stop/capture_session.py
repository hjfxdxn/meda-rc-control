"""Local-only capture records. Human distances apply to one frozen frame only."""
import json
import math
import time
import uuid
from pathlib import Path

def parse_distance(text):
    value=float(text)
    if not math.isfinite(value) or not 0<=value<=100:
        raise ValueError('Enter a distance from 0 to 100 metres')
    return value

class CaptureSession:
    def __init__(self, root):
        self.path=Path(root)/('session_'+uuid.uuid4().hex[:12])
        self.path.mkdir(parents=True,exist_ok=False)
        self.run=1; self.index=0; self.started=time.monotonic()
        self.append('events.jsonl',{'event':'session_created','distance_reference':'vehicle_front_to_stop_line',
            'units':'m','clock_note':'Wall time may be incorrect on Jetson; use elapsed time and IDs.'})

    def append(self,name,record):
        with (self.path/name).open('a',encoding='utf-8') as stream:
            stream.write(json.dumps(record,ensure_ascii=False)+'\n')

    def save_frame(self,raw,marked,kind,metadata):
        import cv2
        self.index+=1
        stem=f'run_{self.run:03d}_frame_{self.index:06d}'
        raw_name=stem+'_raw.jpg'; marked_name=stem+'_preview.jpg'
        if not cv2.imwrite(str(self.path/raw_name),raw): raise OSError('Raw frame save failed')
        if not cv2.imwrite(str(self.path/marked_name),marked): raise OSError('Preview save failed')
        record={'id':stem,'run':self.run,'kind':kind,'elapsed_s':time.monotonic()-self.started,
            'raw_image':raw_name,'preview_image':marked_name,'metadata':metadata,'distance_m':None}
        self.append('frames.jsonl',record)
        return record

    def annotate(self,record,text):
        value=parse_distance(text)
        self.append('distances.jsonl',{'frame_id':record['id'],'run':record['run'],
            'raw_image':record['raw_image'],'distance_m':value,'reference':'vehicle_front_to_stop_line',
            'source':'human_measurement','elapsed_s':time.monotonic()-self.started})
        return value

    def new_run(self):
        self.run+=1
        self.append('events.jsonl',{'event':'new_run','run':self.run,'elapsed_s':time.monotonic()-self.started})
