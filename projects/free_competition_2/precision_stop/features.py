"""Optional known-checkerboard pose, rejecting missing corners and high residuals."""
import cv2
import numpy as np

def checker_pose(frame, box, config):
    cols, rows = config['checker_columns']-1, config['checker_rows']-1
    if min(cols,rows)<2: return None
    h,w=frame.shape[:2]
    x0,y0,x1,y1=map(int,box)
    pad=8; x0=max(0,x0-pad); y0=max(0,y0-pad); x1=min(w,x1+pad); y1=min(h,y1+pad)
    if x1-x0<12 or y1-y0<12: return None
    gray=cv2.cvtColor(frame[y0:y1,x0:x1],cv2.COLOR_BGR2GRAY)
    found,corners=cv2.findChessboardCornersSB(gray,(cols,rows),flags=cv2.CALIB_CB_NORMALIZE_IMAGE)
    if not found: return None
    corners=corners.astype(np.float32); corners[:,:,0]+=x0; corners[:,:,1]+=y0
    points=np.zeros((cols*rows,3),dtype=np.float32)
    points[:,:2]=np.mgrid[1:cols+1,1:rows+1].T.reshape(-1,2)
    points[:,0]*=config['pillar_width_m']/config['checker_columns']
    points[:,1]*=config['pillar_height_m']/config['checker_rows']
    # Origin is the center of the printed face; board ordering may flip by 180 degrees.
    points[:,0]-=config['pillar_width_m']/2
    points[:,1]-=config['pillar_height_m']/2
    k=np.array([[config['fx'],0,config['cx']],[0,config['fy'],config['cy']],[0,0,1]],dtype=float)
    ok,rvec,tvec=cv2.solvePnP(points,corners,k,None,flags=cv2.SOLVEPNP_IPPE)
    if not ok or tvec[2,0]<=0: return None
    projected,_=cv2.projectPoints(points,rvec,tvec,k,None)
    rms=float(np.sqrt(np.mean(np.sum((projected-corners)**2,axis=2))))
    if rms>2: return None
    rotation,_=cv2.Rodrigues(rvec)
    normal=rotation[:,2]
    return {'depth_m':float(tvec[2,0]),'plane_distance_m':abs(float(normal@tvec[:,0])),
            'reprojection_px':rms,'corners':corners,'normal':normal,'translation':tvec[:,0]}
