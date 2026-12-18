"""Select an unambiguous checker pair and distinguish observation from drive range."""
from itertools import combinations
from math import isfinite
from replay_known_distances import deduplicate
from pillar_seam import refine_seam


def select_pair(detections, w, h):
    valid = []
    for d in detections:
        if d['class_id'] != 0 or not .5 <= d['confidence'] <= 1:
            continue
        b = d['xyxy']
        if len(b)==4 and all(map(isfinite,b)) and b[2]>b[0] and b[3]>b[1]:
            valid.append(d)
    boxes = deduplicate(valid)
    if not boxes:
        return [], 'NO_PILLAR'
    if len(boxes)>12:
        return [], 'TOO_MANY_BOXES'
    complete = [d for d in boxes if 5<d['xyxy'][0]<d['xyxy'][2]<w-5
                and 5<d['xyxy'][1]<d['xyxy'][3]<h-5]
    if len(complete)<2:
        return [], 'CLIPPED_PILLAR' if len(complete)<len(boxes) else 'SINGLE_PILLAR'
    candidates = []
    for left,right in combinations(complete,2):
        a,b = left['xyxy'],right['xyxy']
        ha,hb = a[3]-a[1],b[3]-b[1]
        if not (min(ha,hb)>15 and min(ha,hb)/max(ha,hb)>.65 and a[2]<b[0]
                and abs(a[3]-b[3])<.30*max(ha,hb)
                and .20<(a[2]-a[0])/ha<.80 and .20<(b[2]-b[0])/hb<.80):
            continue
        # Physical centre spacing / height is 2.10 / 1.26. Allow perspective.
        ratio=(b[0]+b[2]-a[0]-a[2])/(ha+hb)
        if 1.12 <= ratio <= 2.30:
            candidates.append([left,right])
    if len(candidates)!=1:
        return [], 'AMBIGUOUS_PAIRS' if candidates else 'PAIR_GEOMETRY'
    return candidates[0], 'PAIR_OK'


class PillarRange:
    def __init__(self, profile=None):
        self.profile = profile
        self.last = None
        if profile is not None:
            if not (profile.get('verified') is True and profile.get('size')==[960,544]
                    and all(isinstance(profile.get(k),(int,float)) and isfinite(profile[k]) and profile[k]>0
                            for k in ('focal_px','error_bound_m','min_gap_m','max_gap_m'))
                    and 6 < profile['min_gap_m'] < profile['max_gap_m'] <= 15):
                raise ValueError('Box fallback requires independent calibration and error bounds')

    def measure(self, frame, pair, now):
        previous = self.last
        self.last = None
        if frame.shape[:2] != (544,960) or len(pair)!=2:
            return None, 'NO_PAIR', None, []
        a,b = [d['xyxy'] for d in pair]
        span=(b[0]+b[2]-a[0]-a[2])/2
        if span<=4:
            return None,'BAD_SPAN',None,[]
        profile=self.profile
        focal=profile['focal_px'] if profile else 1045.05194
        box_gap=focal*2.10/span-.09
        seams=[refine_seam(frame,r) for r in (a,b)]
        if all(s is not None for s in seams):
            separation=seams[1]['x']-seams[0]['x']
            if separation<=4:
                return None,'BAD_SEAM_SPAN',box_gap,[]
            gap=1064.3658678327288*2.10/separation-.09
            if abs(gap-box_gap)>max(.65,.12*gap):
                return None,'SEAM_BOX_DISAGREE',box_gap,[]
            self.last=(now,gap,box_gap)
            return gap,'PILLARS',box_gap,seams
        # One fresh box-only sample at low speed, bracketed by reliable seam data.
        if profile and previous and 0<now-previous[0]<=.20:
            bound=profile['error_bound_m']
            lower=box_gap-bound
            if (lower>profile['min_gap_m'] and box_gap+bound<=profile['max_gap_m']
                    and abs(previous[1]-previous[2])<=bound
                    and abs(box_gap-previous[2])<=.35):
                return min(lower,previous[1]),'BOX_CREEP',box_gap,[]
        side='BOTH' if not any(seams) else ('LEFT' if seams[0] is None else 'RIGHT')
        return None, 'SEAM_MISSING_'+side, box_gap, []
