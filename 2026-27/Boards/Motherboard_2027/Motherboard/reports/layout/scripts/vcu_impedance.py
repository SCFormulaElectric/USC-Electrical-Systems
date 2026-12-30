"""Odd-mode quasi-static FEM, linear triangular nodes. Run with numpy/scipy."""
import csv, math
from pathlib import Path
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve

def grid(boundaries, pitch):
    nodes=[0.]
    for end in boundaries:
        start=nodes[-1]
        n=max(1,math.ceil((end-start)/pitch))
        nodes.extend(np.linspace(start,end,n+1)[1:])
    # Region beyond the conductor has progressively coarser elements.
    d=pitch
    while nodes[-1] < 6:
        nodes.append(nodes[-1]+d)
        d*=1.10
    return np.asarray(nodes)

def solve(width,gap,h=.2104,t=.035,er=4.4,mask=.015,mask_er=3.8,pitch=.005):
    x0=gap/2
    x1=x0+width
    y0=h
    y1=h+t
    x=grid([x0-mask,x0,x1,x1+mask],pitch)
    y=grid([h,h+mask,y1,y1+mask],pitch)
    X,Y=np.meshgrid(x,y)
    copper=(X>=x0)&(X<=x1)&(Y>=y0)&(Y<=y1)
    free=(~copper)&(Y>0)&(X>0)
    n=X.size
    a=np.arange(n).reshape(X.shape)
    dx=np.diff(x)[None,:]
    dy=np.diff(y)[:,None]
    xc=X[:-1,:-1]+dx/2
    yc=Y[:-1,:-1]+dy/2
    coat=(yc>h)&((yc<h+mask)|((yc<y1+mask)&(xc>x0-mask)&(xc<x1+mask)))
    def cap(ink,dielectric):
        mat=np.where(yc<h,dielectric,np.where(coat,ink,1))
        # Every rectangular cell is split into two right triangles. For a
        # uniform cell the diagonal Laplacian entry is exactly zero.
        cx=.5*mat*dy/dx
        cy=.5*mat*dx/dy
        left=np.r_[a[:-1,:-1].ravel(),a[1:,:-1].ravel(),a[:-1,:-1].ravel(),a[:-1,1:].ravel()]
        right=np.r_[a[:-1,1:].ravel(),a[1:,1:].ravel(),a[1:,:-1].ravel(),a[1:,1:].ravel()]
        k=np.r_[cx.ravel(),cx.ravel(),cy.ravel(),cy.ravel()]
        A=sp.coo_matrix((np.r_[k,k,-k,-k],(np.r_[left,right,left,right],np.r_[left,right,right,left])),shape=(n,n)).tocsr()
        u=copper.astype(float).ravel()
        active=free.ravel()
        u[active]=spsolve(A[active][:,active],(-A@u)[active])
        return float((u@(A@u))*8.8541878128e-12)
    c0=cap(1,1)
    c=cap(mask_er,er)
    return n,c0*1e12,c*1e12,2/(299792458*math.sqrt(c*c0)),math.sqrt(c/c0)*1e9/299792458

if __name__=='__main__':
    rows=[]
    for family,w,g in [('USB',.32,.20),('CAN',.22,.40)]:
        for case,kwargs in [('nominal',{}),('mesh x2',dict(pitch=.0025)),('KiCad mask',dict(mask=.010,pitch=.0025)),('no mask',dict(mask_er=1.0)),('h -10%',dict(h=.18936)),('h +10%',dict(h=.23144)),('etch -20um',dict(delta=-.02)),('etch +20um',dict(delta=.02))]:
            delta=kwargs.pop('delta',0)
            row=(family,case,w+delta,g-delta,kwargs.get('h',.2104),kwargs.get('mask_er',3.8),kwargs.get('mask',.015),*solve(w+delta,g-delta,**kwargs))
            rows.append([round(x,5) if isinstance(x,float) else x for x in row])
            print(rows[-1],flush=True)
    with (Path(__file__).resolve().parents[1]/'vcu-impedance.csv').open('w',newline='') as fp:
        writer=csv.writer(fp)
        writer.writerow(['pair','screen','width_mm','gap_mm','h_mm','mask_Dk','mask_mm','nodes','C_air_pF_per_m','C_pF_per_m','Zdiff_ohm','delay_ps_per_mm'])
        writer.writerows(rows)
