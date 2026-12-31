"""Fantasy silhouette puppet renderer. All dimensions are in skeleton-space pixels."""
import math
from PIL import Image, ImageDraw

INK=(10,10,15,255); EDGE=(29,28,35,255); WHITE=(242,240,239,255)

def _p(v): return tuple(round(x) for x in v)
def _mix(a,b,t): return tuple(x+(y-x)*t for x,y in zip(a,b))
def _normal(a,b):
    x,y=b[0]-a[0],b[1]-a[1]; n=max(1e-6,math.hypot(x,y)); return (-y/n,x/n)
def _poly(d,pts,fill,outline=None,w=1):
    q=[_p(p) for p in pts]; d.polygon(q,fill=fill)
    if outline: d.line(q+[q[0]],fill=outline,width=max(1,round(w)),joint='curve')
def _stroke(d,pts,fill,w):
    q=[_p(p) for p in pts]; w=max(1,round(w)); d.line(q,fill=fill,width=w,joint='curve')
    for x,y in q: d.ellipse((x-w//2,y-w//2,x+w//2,y+w//2),fill=fill)
def _band(d,a,b,wa,wb,fill,edge,ew):
    nx,ny=_normal(a,b); q=[(a[0]+nx*wa,a[1]+ny*wa),(b[0]+nx*wb,b[1]+ny*wb),(b[0]-nx*wb,b[1]-ny*wb),(a[0]-nx*wa,a[1]-ny*wa)]
    _poly(d,q,fill,edge,ew)
def _hand(d,p,angle,size,gesture):
    x,y=p; dx,dy=math.cos(angle),math.sin(angle); nx,ny=-dy,dx
    def at(u,v): return (x+dx*u+nx*v,y+dy*u+ny*v)
    _stroke(d,[p,at(size*.55,0)],INK,size*.65)
    if gesture=='fist':
        d.ellipse((round(x-size*.1),round(y-size*.48),round(x+size*.95),round(y+size*.48)),fill=INK)
    elif gesture=='point':
        _stroke(d,[at(size*.4,0),at(size*1.45,0)],INK,size*.27)
    else:
        for k in range(4):
            off=(k-1.5)*size*.18
            _stroke(d,[at(size*.4,off),at(size*(1.12-abs(k-1.5)*.12),off*1.35)],INK,size*.18)
        _stroke(d,[at(size*.4,-size*.12),at(size*.75,-size*.65)],INK,size*.25)

def _draw_viseme_mouth(draw, center, frame, scale):
    """Render a distinct procedural mouth profile selected from 43 visemes."""
    from rig2d.viseme_alignment import VISEME_SHAPES
    shape=frame.get("mouth_shape","SIL")
    default=VISEME_SHAPES.get(shape,VISEME_SHAPES["SIL"])
    opening=max(0.,min(1.,float(frame.get("mouth",default[0]))))
    width=max(0.,min(1.,float(frame.get("mouth_width",default[1]))))
    roundness=max(0.,min(1.,float(frame.get("mouth_roundness",default[2]))))
    teeth=max(0.,min(1.,float(frame.get("mouth_teeth",default[3]))))
    tongue=max(0.,min(1.,float(frame.get("mouth_tongue",default[4]))))
    x,y=center
    half_w=(1.8+width*3.4)*scale
    half_h=(.35+opening*3.4)*scale
    box=(round(x-half_w),round(y-half_h),round(x+half_w),round(y+half_h))
    draw.ellipse(box,fill=(91,30,43,255))
    if opening>.10 and teeth>.28:
        tooth_h=max(.6,half_h*min(.72,teeth*.58))
        draw.rounded_rectangle((round(x-half_w*.72),round(y-half_h*.85),
                                round(x+half_w*.72),round(y-half_h*.85+tooth_h)),
                               radius=max(1,round(scale*.5)),fill=(246,235,218,255))
    if opening>.16 and tongue>.06:
        tw=half_w*min(.75,.35+tongue*.45)
        th=max(.6,half_h*tongue*.55)
        draw.ellipse((round(x-tw),round(y+half_h-th*1.3),
                      round(x+tw),round(y+half_h+th*.7)),fill=(190,83,103,255))
    if roundness<.25 and opening>.08:
        draw.line((round(x-half_w*.8),round(y),round(x+half_w*.8),round(y)),
                  fill=(35,13,22,255),width=max(1,round(scale*.45)))

def draw_silhouette(image,pts,frame,scale=1,palette=None,style='hoodie',supersample=3):
    """Draw in a bounded RGBA tile, preserving the input image and returning no state."""
    if scale<=0: raise ValueError('scale must be positive')
    if style not in ('hoodie','warrior'): raise ValueError('unknown style')
    s=float(scale); margin=65*s; xs=[p[0] for p in pts.values()]; ys=[p[1] for p in pts.values()]
    left=math.floor(min(xs)-margin); top=math.floor(min(ys)-margin); right=math.ceil(max(xs)+margin); bottom=math.ceil(max(ys)+margin)
    k=max(1,min(4,int(supersample))); tile=Image.new('RGBA',((right-left)*k,(bottom-top)*k)); d=ImageDraw.Draw(tile)
    p={n:((x-left)*k,(y-top)*k) for n,(x,y) in pts.items()}; u=s*k; f=frame.get('facing',1); f=1 if f>=0 else -1
    col={'cloth':WHITE,'shade':(174,172,187,255),'pants':(24,24,31,255),'trim':(117,115,132,255),'accent':(117,76,53,255),'scarf':(194,169,139,255)}
    col.update(palette or {}); col={n:(tuple(c)+(255,) if len(c)==3 else tuple(c)) for n,c in col.items()}
    n,h,head=p['neck'],p['hip'],p['head']; sway=frame.get('cloth_sway',0)*5*u*f
    if style=='hoodie':
        a=(n[0]-f*9*u,n[1]-5*u); b=(n[0]-f*23*u,n[1]-40*u)
        _stroke(d,[a,b],INK,5*u); _stroke(d,[a,b],col['trim'],2*u)
        _stroke(d,[(a[0]-f*8*u,a[1]),(a[0]+f*5*u,a[1]-4*u)],INK,3*u)
    for side in ('l','r'):
        knee,foot=p['knee_'+side],p['foot_'+side]
        _band(d,h,knee,9*u,7*u,col['pants'],INK,1.7*u); _band(d,knee,foot,7*u,4.5*u,col['pants'],INK,1.7*u)
        _stroke(d,[_mix(h,knee,.2),_mix(h,knee,.7)],EDGE,1.2*u)
        _stroke(d,[foot,(foot[0]+f*8*u,foot[1]+u)],INK,4*u)
        _stroke(d,[(foot[0],foot[1]+2*u),(foot[0]+f*8*u,foot[1]+3*u)],col['shade'],1.2*u)
    for side in ('l','r'):
        elbow,hand=p['elbow_'+side],p['hand_'+side]
        _band(d,n,elbow,7*u,5.5*u,col['cloth'],INK,1.8*u); _band(d,elbow,hand,5.5*u,4*u,col['cloth'],INK,1.8*u)
        _stroke(d,[_mix(elbow,hand,.55),_mix(elbow,hand,.8)],col['shade'],1*u)
    torso=[(n[0]-10*u,n[1]),(n[0]+10*u,n[1]),(h[0]+10*u+sway,h[1]+5*u),(h[0]-10*u+sway,h[1]+5*u)]
    _poly(d,torso,col['cloth'],INK,2*u)
    _stroke(d,[(n[0]-7*u,n[1]+6*u),(h[0]-6*u,h[1]),(h[0]+7*u,h[1]+2*u)],col['shade'],1.2*u)
    _stroke(d,[(h[0]-9*u,h[1]+3*u),(h[0]+9*u,h[1]+3*u)],col['trim'],1.2*u)
    if style=='hoodie':
        _stroke(d,[(n[0]-6*u,n[1]),(n[0],n[1]+7*u),(n[0]+7*u,n[1])],col['shade'],2*u)
        for off in (-3,3):
            _stroke(d,[(n[0]+off*u,n[1]+5*u),(n[0]+off*u,n[1]+19*u)],INK,1.2*u)
        _poly(d,[(h[0]-7*u,h[1]-10*u),(h[0]+7*u,h[1]-10*u),(h[0]+5*u,h[1]-4*u),(h[0]-5*u,h[1]-4*u)],col['cloth'],col['shade'],.8*u)
    else:
        _stroke(d,[(n[0]-11*u,n[1]),(n[0]+9*u,n[1]+10*u),(n[0]+13*u,n[1]+16*u)],col['scarf'],5*u)
        _stroke(d,[(h[0]-10*u,h[1]),(h[0]+10*u,h[1])],col['accent'],3*u)
    _stroke(d,[n,(head[0],head[1]+9*u)],INK,5*u)
    x,y=head; rx,ry=15*u,16*u
    d.ellipse((round(x-rx),round(y-ry),round(x+rx),round(y+ry)),fill=INK)
    face=frame.get('face_channels') or {}; blink=max(0,min(1,float(face.get('blink',frame.get('blink',0)))))
    openness=max(.04,min(1.5,float(face.get('eye_open',1))))*(1-blink)
    expression=frame.get('expression','neutral'); tilt={'angry':.45,'sad':-.25,'surprised':0}.get(expression,0)
    for off in (-5,5):
        ex=x+f*off*u; ey=y-2*u; ew=4*u; eh=3*u*openness
        if blink>.9: _stroke(d,[(ex-ew,ey),(ex+ew,ey)],WHITE,.7*u); continue
        _poly(d,[(ex-ew,ey-eh),(ex+ew,ey-eh+tilt*off*u*.25),(ex+ew*.65,ey+eh),(ex-ew*.55,ey+eh)],WHITE)
    _draw_viseme_mouth(d,(x,y+6*u),frame,u)
    for side in ('l','r'):
        elbow,hand=p['elbow_'+side],p['hand_'+side]; angle=math.atan2(hand[1]-elbow[1],hand[0]-elbow[0]); _hand(d,hand,angle,4*u,frame.get('gesture','open'))
    tile=tile.resize((right-left,bottom-top),Image.Resampling.LANCZOS)
    if image.mode=='RGBA': image.alpha_composite(tile,(left,top))
    else: image.paste(tile,(left,top),tile)
