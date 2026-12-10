"""Experimental central checker seam refinement inside an existing YOLO box."""
import cv2
import numpy as np

def refine_seam(frame,box):
    x0,y0,x1,y1=map(float,box);h,w=frame.shape[:2]
    if x0<3 or y0<3 or x1>w-3 or y1>h-3:return None
    bw=x1-x0;bh=y1-y0
    if bw<14 or bh<30:return None
    left=max(0,int(x0+.25*bw));right=min(w,int(x1-.25*bw))
    top=max(0,int(y0+.12*bh));bottom=min(h,int(y1-.12*bh))
    if right-left<4 or bottom-top<10:return None
    gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
    patch=gray[top:bottom,left:right].astype(np.float32)
    # Row transitions are excluded by looking for strong horizontal contrast.
    gradient=np.abs(cv2.Sobel(patch,cv2.CV_32F,1,0,ksize=3))/4
    gradient[:,:1]=0;gradient[:,-1:]=0
    xs=np.argmax(gradient,axis=1);scores=gradient[np.arange(len(xs)),xs]
    keep=scores>=35
    if int(keep.sum())<max(10,.45*len(xs)):return None
    points=np.column_stack((xs[keep]+left,np.arange(len(xs))[keep]+top)).astype(np.float32)
    vx,vy,cx,cy=cv2.fitLine(points,cv2.DIST_L1,0,.01,.01).ravel()
    if abs(vy)<.8 or abs(vx/vy)>.3:return None
    predicted=cx+(points[:,1]-cy)*vx/vy
    residual=np.abs(points[:,0]-predicted)
    if float(np.median(residual))>max(1.5,.05*bw):return None
    inliers=residual<max(2,.08*bw)
    if float(np.mean(inliers))<.65:return None
    ymid=(y0+y1)/2;centre=float(cx+(ymid-cy)*vx/vy)
    return {'x':centre,'y':ymid,'top':[float(cx+(top-cy)*vx/vy),top],
            'bottom':[float(cx+(bottom-cy)*vx/vy),bottom],
            'median_residual_px':float(np.median(residual)),
            'inlier_fraction':float(np.mean(inliers))}
