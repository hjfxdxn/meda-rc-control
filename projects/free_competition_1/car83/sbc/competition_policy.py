"""Real-car test candidate: associate nearby no-entry signs with the selected path."""
import math
from vehicle_geometry import GEOMETRY
from competition_control import CompetitionControl


def ground(px, py, object_height=0):
    v=(py-240)/GEOMETRY.focal
    denominator=v*math.cos(GEOMETRY.pitch)+math.sin(GEOMETRY.pitch)
    if denominator<=.001:
        return None
    z=(GEOMETRY.height-object_height)*(math.cos(GEOMETRY.pitch)-v*math.sin(GEOMETRY.pitch))/denominator
    x=(px-320)/GEOMETRY.focal*(math.cos(GEOMETRY.pitch)*z+math.sin(GEOMETRY.pitch)*(GEOMETRY.height-object_height))
    return (x,z) if .05<z<8 else None


class RouteControl(CompetitionControl):
    preferred = None

    def direction(self, arrow, rows, fork, junction, shape):
        chosen=arrow if arrow in ('left','right') else self.preferred
        if chosen in ('left','right'):
            # A distant billboard beside a later road is not evidence that the
            # immediate arrow-selected branch is forbidden. Check its ground
            # distance to the selected visible path in step(), instead.
            self.blocked=None
            self.direction_conflict={'arrow_left','arrow_right'} <= set().union(*self.history)
            return chosen
        return super().direction(arrow,rows,fork,junction,shape)

    def step(self, observation, request, now):
        result=super().step(observation,request,now)
        if result[1] == 0:
            return result
        points=[p for x,y in observation.get('path',[]) if (p:=ground(x,y)) is not None]
        def distance_to_path(p, path):
            distances=[]
            for a,b in zip(path,path[1:]):
                dx,dz=b[0]-a[0],b[1]-a[1]
                t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dz)/max(1e-8,dx*dx+dz*dz)))
                distances.append(math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dz))
            return min(distances,default=float('inf'))
        alternatives=[p for y,centers in observation.get('rows',[]) for x in centers
                      if (p:=ground(x,y)) is not None and distance_to_path(p,points)>.12]
        for d in self.detections:
            if d.label!='no_entry' or 'no_entry' not in self.stable:
                continue
            x1,y1,x2,y2=d.box
            h,w=observation.get('shape',(480,640))[:2]
            # A clipped box shifts its apparent centre toward the image. It cannot
            # provide a reliable ground anchor for deciding which road owns a sign.
            if x1<=2 or y1<=2 or x2>=w-2 or y2>=h-2:
                continue
            p=ground((x1+x2)/2,y2,.04)
            if p is None or p[1]>1.5:
                continue
            selected=distance_to_path(p,points)
            other=min((math.hypot(p[0]-a[0],p[1]-a[1]) for a in alternatives),default=float('inf'))
            # A sign beside a straight approach can belong to the upcoming fork.
            # Use a tighter corridor only when a continuous route extends past it.
            beyond = any(z < p[1]-.12 for _,z in points)
            clear_straight = (not observation.get('visible_fork') and request[1]=='follow'
                              and beyond and len(points)>=8 and abs(request[2])<=8)
            corridor = .25 if clear_straight else .45
            if selected<.45 and abs(selected-other)<=.03:
                return 0,0,'NO_ENTRY_AMBIGUOUS'
            if selected<corridor and selected+.03<other:
                return 0,0,'NO_ENTRY_ON_SELECTED_PATH'
        return result
