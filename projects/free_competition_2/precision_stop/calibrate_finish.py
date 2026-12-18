"""Build a draft red-line calibration from stationary C270n images and tape measurements."""
import argparse
import csv
import json
from pathlib import Path

import cv2
from finish_range import FinishRange, red_edge


def collect(csv_path):
    pairs=[]
    with csv_path.open(encoding='utf-8-sig',newline='') as stream:
        for row in csv.DictReader(stream):
            path=csv_path.parent/row['image']
            image=cv2.imread(str(path))
            if image is None or image.shape[:2]!=(544,960):
                raise ValueError(f'Expected a raw 960x544 image: {path}')
            edge=red_edge(image)
            if edge is None:
                raise ValueError(f'No continuous red stripe: {path}')
            print(f'{path.name}: row {edge[0]:.2f}, measured {row["bumper_m"]} m')
            pairs.append([round(edge[0],3),float(row['bumper_m'])])
    return sorted(pairs)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('measurements',type=Path)
    parser.add_argument('output',type=Path)
    for key in ['max-speed-m-s','latency-s','coast-m','margin-m','agreement-m','line-beyond-pillars-m']:
        parser.add_argument('--'+key,required=True,type=float)
    args=vars(parser.parse_args())
    target=args.pop('output')
    args['row_gap_m']=collect(args.pop('measurements'))
    checked=FinishRange(dict(args,verified=True))
    print(f'Proposed stop threshold: {checked.stop:.3f} m. Verify with independent images and stopping tests.')
    with target.open('x',encoding='utf-8') as stream:
        json.dump(dict(args,verified=False),stream,indent=2,allow_nan=False)


if __name__=='__main__':
    main()
