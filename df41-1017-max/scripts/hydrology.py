
# -*- coding: utf-8 -*-
"""Stage 1 hydrology: priority-flood fill, D8 flow, accumulation, rivers, lakes, basins."""
import numpy as np, os, heapq, json, math, sys
from collections import deque
sys.path.insert(0, r'D:\SAHD-Bench\df41\scripts')
from lib_terrain import PX,W,H,E0,N0,INTERIM

def neighbors(idx):
    r,c=divmod(idx,W)
    out=[]
    for dr in (-1,0,1):
        for dc in (-1,0,1):
            if dr==0 and dc==0: continue
            rr,cc=r+dr,c+dc
            if 0<=rr<H and 0<=cc<W:
                out.append((rr*W+cc, abs(dr)+abs(dc)))
    return out

def priority_flood(z, water):
    land=~water
    filled=z.astype(np.float32).copy()
    parent=np.full(H*W,-1,np.int32)
    visited=water.copy()
    heap=[]
    zf=z.ravel(); wf=water.ravel(); vis=visited.ravel()
    # seed land cells adjacent to water
    for idx in np.nonzero(land.ravel())[0]:
        r,c=divmod(int(idx),W)
        found=False
        for dr in (-1,0,1):
            for dc in (-1,0,1):
                if dr==0 and dc==0: continue
                rr,cc=r+dr,c+dc
                if 0<=rr<H and 0<=cc<W and wf[rr*W+cc]:
                    found=True; break
            if found: break
        if found:
            vis[idx]=True
            heapq.heappush(heap,(float(zf[idx]),int(idx)))
    print('seeds',len(heap))
    while heap:
        f,idx=heapq.heappop(heap)
        r,c=divmod(idx,W)
        for nb,dist in neighbors(idx):
            if vis[nb]: continue
            vis[nb]=True
            nz=float(zf[nb])
            nf=max(nz,f)
            zf[nb]=nf
            parent[nb]=idx
            heapq.heappush(heap,(nf,nb))
    print('visited',vis.mean(),'filled max',float(zf.max()))
    return zf,parent,vis

def flow_dirs(zfilled, parent, water):
    """Choose steepest lower filled neighbor; if flat, use priority-flood parent."""
    zf=zfilled.ravel(); par=parent.ravel(); wf=water.ravel()
    dir_idx=np.full(H*W,-1,np.int32)  # target flat index, -2 for water outlet
    # precompute offsets with distances
    offs=[(-1,-1,1.41421356),(-1,0,1.0),(-1,1,1.41421356),(0,-1,1.0),
          (0,1,1.0),(1,-1,1.41421356),(1,0,1.0),(1,1,1.41421356)]
    for idx in np.nonzero(~wf)[0]:
        r,c=divmod(int(idx),W)
        cur=float(zf[idx]); best=None; bestslope=-1
        for dr,dc,dist in offs:
            rr,cc=r+dr,c+dc
            if not (0<=rr<H and 0<=cc<W): continue
            nb=rr*W+cc
            if wf[nb]:
                # outlet; slope down to 0
                if cur>0:
                    slope=(cur-0.0)/dist
                    if slope>bestslope:
                        bestslope=slope; best=-2
                continue
            drop=cur-float(zf[nb])
            if drop>1e-6:
                slope=drop/dist
                if slope>bestslope:
                    bestslope=slope; best=nb
        if best is None or (best!=-2 and bestslope<=0):
            if par[idx]>=0:
                best=par[idx]
        if best is None:
            # find adjacent water
            for dr,dc,dist in offs:
                rr,cc=r+dr,c+dc
                if 0<=rr<H and 0<=cc<W and wf[rr*W+cc]:
                    best=-2; break
        dir_idx[idx]=best
    return dir_idx

def accumulate(dir_idx, water):
    N=H*W; wf=water.ravel()
    indeg=np.zeros(N,np.int32); target=np.full(N,-1,np.int64)
    for idx in np.nonzero(~wf)[0]:
        b=dir_idx[idx]
        if b==-2:
            continue
        if b>=0:
            target[idx]=b; indeg[b]+=1
    acc=np.ones(N,np.float64)
    q=deque(np.nonzero((~wf)&(indeg==0))[0].tolist())
    order=[]
    while q:
        idx=q.popleft(); order.append(idx)
        b=target[idx]
        if b>=0:
            acc[b]+=acc[idx]
            indeg[b]-=1
            if indeg[b]==0: q.append(b)
    rem=int(((~wf)&(indeg>0)).sum())
    print('processed',len(order),'remaining cycles',rem)
    return acc.reshape(H,W), target.reshape(H,W)

if __name__=='__main__':
    z=np.load(os.path.join(INTERIM,'terrain_smooth.npy')).astype(np.float32)
    water=np.load(os.path.join(INTERIM,'water_smooth.npy')).astype(bool)
    print('land cells',int((~water).sum()))
    zf,parent,vis=priority_flood(z,water)
    np.save(os.path.join(INTERIM,'filled_smooth.npy'),zf.reshape(H,W))
    np.save(os.path.join(INTERIM,'parent_smooth.npy'),parent.reshape(H,W))
    dir_idx=flow_dirs(zf,parent,water)
    np.save(os.path.join(INTERIM,'dir_smooth.npy'),dir_idx.reshape(H,W))
    acc,target=accumulate(dir_idx,water)
    np.save(os.path.join(INTERIM,'acc_smooth.npy'),acc)
    np.save(os.path.join(INTERIM,'target_smooth.npy'),target)
    land=~water
    print('acc land quantiles',np.percentile(acc[land],[50,75,90,95,97,98,99,99.5,99.8,99.9,99.95,99.99]))
    for th in [50,100,150,200,300,500,800,1200]:
        print('threshold',th,'river cells',int(((acc>=th)&land).sum()),'length km',float(((acc>=th)&land).sum())*PX/1000)
