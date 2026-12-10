"""Audit labelled ranges without assuming a camera-mode conversion or opening serial."""
import argparse
import csv
import json
from pathlib import Path
from PIL import Image

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--session',type=Path,required=True)
    parser.add_argument('--annotations',type=Path,required=True)
    parser.add_argument('--config',type=Path,default=Path(__file__).with_name('config.c270-reference-640x480.json'))
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    c=json.loads(args.config.read_text())
    labels={r['file']:r for r in json.loads(args.annotations.read_text()) if r['session']==args.session.name}
    rows=[]
    for line in (args.session/'distances.jsonl').read_text().splitlines():
        record=json.loads(line); name=record['raw_image']
        with Image.open(args.session/name) as image:w,h=image.size
        boxes=sorted(labels.get(name,{}).get('boxes_xyxy',[]))
        row={'image':name,'labelled_front_gap_m':record['distance_m'],'width':w,'height':h,
             'public_reference_applicable':(w,h)==(c['image_width'],c['image_height']),
             'pair_separation_px':None,'implied_fx_px':None,'status':'NEED_TWO_COMPLETE_PILLARS'}
        # Original human review coordinates used a 960x540 review canvas.
        # Horizontal coordinates are unchanged in the 960x544 raw images.
        if len(boxes)==2 and all(b[0]>3 and b[2]<w-3 and b[1]>3 and b[3]<540-3 for b in boxes):
            separation=(boxes[1][0]+boxes[1][2]-boxes[0][0]-boxes[0][2])/2
            implied=(record['distance_m']+c['camera_to_front_m']+c['pillar_plane_beyond_line_m'])*separation/c['pillar_center_spacing_m']
            row.update(pair_separation_px=separation,implied_fx_px=round(implied,2),
                       status='DIAGNOSTIC_ONLY_UNVERIFIED_CAMERA_MODE')
        rows.append(row)
    args.output.mkdir(parents=True,exist_ok=True)
    report={'reference_config':str(args.config),'rows':rows,
            'note':'Implied focal length assumes equal-depth pillars, reviewed box centres and pillar plane at finish. It is NOT a calibrated camera parameter or independent accuracy validation. No mode conversion was accepted.'}
    (args.output/'distance_audit.json').write_text(json.dumps(report,indent=2))
    with (args.output/'distance_audit.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
