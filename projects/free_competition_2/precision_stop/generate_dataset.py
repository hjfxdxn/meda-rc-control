"""Render illustrative checker pillars. Synthetic validation is not track validation."""
import argparse
import json
import math
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

ROOT = Path(__file__).resolve().parent

def render(c, rng, split):
    w, h = c['image_width'], c['image_height']
    # Distinct background palettes by split reduce exact-scene duplication.
    palettes = {'train': (145, 200), 'val': (115, 160), 'test': (190, 225)}
    shade = rng.randint(*palettes[split])
    im = Image.new('RGB', (w, h), (shade, shade, min(255, shade+10)))
    d = ImageDraw.Draw(im)
    horizon = rng.randint(150, 260)
    d.rectangle((0, horizon, w, h), fill=(shade-35, shade-30, shade-25))
    for _ in range(18):
        x, y = rng.randrange(w), rng.randrange(h)
        color = tuple(rng.randrange(40, 230) for _ in range(3))
        d.rectangle((x, y, x+rng.randrange(5, 100), y+rng.randrange(5, 80)), fill=color)
    labels = []
    z = rng.uniform(0.65, 18)
    yaw = rng.uniform(-0.25, 0.25)
    offset = rng.uniform(-0.45, 0.45)
    pitch_shift = rng.uniform(-45, 45)
    focal = c['fx'] * rng.uniform(.85, 1.15)
    def project(x, height):
        x -= offset
        xc = math.cos(yaw)*x - math.sin(yaw)*z
        zc = math.sin(yaw)*x + math.cos(yaw)*z
        return (w/2 + focal*xc/zc,
                c['cy'] + pitch_shift + focal*(c['camera_height_m']-height)/zc)
    # Include negative images and single-pillar views.
    present = rng.random() > .12
    for side in (-1, 1):
        if not present or rng.random() < .08:
            continue
        center = side*c['pillar_center_spacing_m']/2
        # Render the printed pattern only; the extra 1 cm location is unconfirmed.
        pw, ph = c['pillar_width_m'], c.get('checker_pattern_height_m', c['pillar_height_m'])
        corners = [project(center+x, y) for x, y in [(-pw/2,0),(pw/2,0),(pw/2,ph),(-pw/2,ph)]]
        x0=max(0,min(p[0] for p in corners)); x1=min(w,max(p[0] for p in corners))
        y0=max(0,min(p[1] for p in corners)); y1=min(h,max(p[1] for p in corners))
        if x1-x0<3 or y1-y0<6:
            continue
        cols, rows = c['checker_columns'], c['checker_rows']
        white, black = rng.randint(180,255), rng.randint(0,65)
        for row in range(rows):
            for col in range(cols):
                xa=center-pw/2+pw*col/cols; xb=xa+pw/cols
                ya=ph*row/rows; yb=ya+ph/rows
                v=white if (row+col)%2 else black
                d.polygon([project(xa,ya),project(xb,ya),project(xb,yb),project(xa,yb)],fill=(v,v,v))
        labels.append(f'0 {(x0+x1)/2/w:.6f} {(y0+y1)/2/h:.6f} {(x1-x0)/w:.6f} {(y1-y0)/h:.6f}')
    im=ImageEnhance.Brightness(im).enhance(rng.uniform(.65,1.25))
    im=im.filter(ImageFilter.GaussianBlur(rng.uniform(0,1.6)))
    return im, labels

def main():
    p=argparse.ArgumentParser(); p.add_argument('--output',default='dataset'); p.add_argument('--train',type=int,default=600)
    args=p.parse_args(); c=json.loads((ROOT/'config.json').read_text()); out=Path(args.output).resolve()
    for split, count, seed in [('train',args.train,401),('val',100,402),('test',100,403)]:
        rng=random.Random(seed)
        for kind in ('images','labels'): (out/kind/split).mkdir(parents=True,exist_ok=True)
        for i in range(count):
            im, labels=render(c,rng,split); name=f'{split}_{i:05d}'
            im.save(out/'images'/split/(name+'.jpg'), quality=90)
            (out/'labels'/split/(name+'.txt')).write_text('\n'.join(labels))
    (out/'data.yaml').write_text(f'path: {out.as_posix()}\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n  0: checker_pillar\n')
    (out/'provenance.json').write_text(json.dumps({'type':'synthetic bootstrap only','geometry':c,'seeds':[401,402,403]},indent=2))
    print(out/'data.yaml')

if __name__=='__main__': main()
