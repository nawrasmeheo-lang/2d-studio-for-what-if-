"""Analytic two-link IK in a local Cartesian plane."""
from math import atan2,acos,hypot,cos,sin
def solve(root,target,l1,l2,bend=1):
    if l1<=0 or l2<=0: raise ValueError("lengths must be positive")
    dx,dy=target[0]-root[0],target[1]-root[1]
    d=hypot(dx,dy)
    if d<1e-10: dx,dy=1.,0.
    d=max(abs(l1-l2)+1e-8,min(l1+l2-1e-8,d))
    base=atan2(dy,dx)
    offset=acos(max(-1,min(1,(l1*l1+d*d-l2*l2)/(2*l1*d))))
    a=base+(1 if bend>=0 else -1)*offset
    return (root[0]+l1*cos(a),root[1]+l1*sin(a)),(root[0]+d*cos(base),root[1]+d*sin(base))
