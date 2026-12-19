"""Batch all candidate offsets, retaining original rounding and tie order."""
import numpy as np
import omr

def align(ink, pts, cx=0, cy=0, search=14, step=2):
    points = np.asarray(pts)
    def sweep(x, y, radius, stride):
        xs = np.arange(x-radius,x+radius+1,stride)
        ys = np.arange(y-radius,y+radius+1,stride)
        def mean(off):
            row, col = off
            xx = np.rint(points[:,0,None]+xs[:,None,None]+col).astype(np.int32)
            yy = np.rint(points[:,1,None]+ys[:,None,None]+row).astype(np.int32)
            np.clip(xx,0,ink.shape[1]-1,out=xx)
            np.clip(yy,0,ink.shape[0]-1,out=yy)
            return ink[yy[:,None],xx[None,:]].mean(-1)
        contrast = np.minimum.reduce([mean(a) for a in omr._ARCS])-0.5*mean(omr._CORE)
        score = np.percentile(contrast,75,axis=-1)
        iy,ix = np.unravel_index(score.argmax(),score.shape)
        return score[iy,ix],(int(xs[ix]),int(ys[iy]))
    best,pos = sweep(cx,cy,search,step)
    if step > 1:
        score,fine = sweep(*pos,1,1)
        if score > best: return fine
    return pos
