"""Offline animation quality metrics for sampled character trajectories."""
import math

def bone_error(points,lengths=None):
    lengths=lengths or {("neck","elbow_l"):27,("elbow_l","hand_l"):27,("neck","elbow_r"):27,("elbow_r","hand_r"):27,("hip","knee_l"):30,("knee_l","foot_l"):30,("hip","knee_r"):30,("knee_r","foot_r"):30}
    return max((abs(math.dist(points[a],points[b])-n) for (a,b),n in lengths.items()),default=0.)

def foot_sliding(samples,side="l"):
    """RMS horizontal world-foot speed during consecutive confident contacts."""
    velocities=[]
    for a,b in zip(samples,samples[1:]):
        dt=b["time"]-a["time"]
        if dt<=0: raise ValueError("Samples must be time ordered")
        if min(a["contacts"][side],b["contacts"][side])>.9:
            x1=a["x"]+a["points"]["foot_"+side][0]
            x2=b["x"]+b["points"]["foot_"+side][0]
            velocities.append((x2-x1)/dt)
    return math.sqrt(sum(v*v for v in velocities)/len(velocities)) if velocities else None

def jerk(values,dt):
    """RMS third finite difference; diagnostic only, not a quality guarantee."""
    if dt<=0: raise ValueError("dt must be positive")
    j=[(d-3*c+3*b-a)/dt**3 for a,b,c,d in zip(values,values[1:],values[2:],values[3:])]
    return math.sqrt(sum(x*x for x in j)/len(j)) if j else None

def report(samples):
    if not samples: raise ValueError("No samples")
    return {"max_bone_error":max(bone_error(s["points"]) for s in samples),
            "left_foot_sliding":foot_sliding(samples,"l"),
            "right_foot_sliding":foot_sliding(samples,"r")}
