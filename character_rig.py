"""Layered procedural character rig; replace primitive art with sprite layers later."""
import math
from character_engine import skeleton
from character_physics import face_controls
from character_locomotion import decorate_performance

def transform(p,origin,scale,rotation,facing):
    x,y=p; c=math.cos(rotation); s=math.sin(rotation)
    return (origin[0]+facing*scale*(x*c-y*s),origin[1]+scale*(x*s+y*c))
def segment(draw,a,b,width,color):
    draw.line((a,b),fill=color,width=width)
    for x,y in (a,b):
        draw.ellipse((x-width/2,y-width/2,x+width/2,y+width/2),fill=color)
def render_legacy_character(image,frame,origin,scale=1,palette=None):
    from PIL import ImageDraw
    colors={"outline":(20,20,27),"skin":(218,171,132),"cloth":(110,44,53),"legs":(65,72,85),"eye":(24,20,25)}
    colors.update(palette or {})
    d=ImageDraw.Draw(image); raw=frame.get("skeleton_override") or skeleton(frame)
    pts={k:transform(v,(origin[0],origin[1]+frame["root_y"]*scale),scale,frame["torso_rotation"],frame["facing"]) for k,v in raw.items()}
    w=max(2,round(8*scale)); outline=max(w+2,round(11*scale))
    chains=[("hip","knee_l","foot_l"),("hip","knee_r","foot_r"),("neck","elbow_l","hand_l"),("neck","elbow_r","hand_r")]
    for a,b,c in chains:
        segment(d,pts[a],pts[b],outline,colors["outline"]); segment(d,pts[b],pts[c],outline,colors["outline"])
        color=colors["legs"] if a=="hip" else colors["skin"]
        segment(d,pts[a],pts[b],w,color); segment(d,pts[b],pts[c],w,color)
    segment(d,pts["neck"],pts["hip"],outline+6,colors["outline"])
    segment(d,pts["neck"],pts["hip"],w+6,colors["cloth"])
    x,y=pts["head"]; radius=12*scale
    sway=frame.get("hair_sway",0)*20*scale
    cloth=frame.get("cloth_sway",0)*20*scale
    d.polygon([(pts["neck"][0]-5*scale,pts["neck"][1]),(pts["hip"][0]-9*scale,pts["hip"][1]+8*scale),(pts["hip"][0]-15*scale+cloth,pts["hip"][1]+14*scale)],fill=colors["cloth"],outline=colors["outline"])
    d.polygon([(x-12*scale,y),(x-9*scale+sway,y-15*scale),(x+9*scale+sway,y-15*scale),(x+12*scale,y)],fill=colors["outline"])
    d.ellipse((x-radius,y-radius,x+radius,y+radius),fill=colors["skin"],outline=colors["outline"],width=max(1,round(2*scale)))
    face=face_controls(frame["expression"],frame["mouth"],frame["blink"])
    channels=frame.get("face_channels")
    if channels:
        face.update(brow=channels["brow"],smile=channels["smile"],eyes=max(0,1+channels["eye_open"]-channels["blink"]))
    f=frame["facing"]
    for offset in (-4,4):
        ex=x+offset*scale*f; ey=y-2*scale
        ew=max(1,2*scale); eh=max(.5,2*scale*face["eyes"])
        d.ellipse((ex-ew,ey-eh,ex+ew,ey+eh),fill=colors["eye"])
        d.line((ex-2*scale,ey-4*scale-face["brow"]*scale,ex+2*scale,ey-4*scale+face["brow"]*scale),fill=colors["eye"],width=max(1,round(scale)))
    my=y+5*scale; mw=(1+5*face["mouth"])*scale
    d.ellipse((x-3*scale,my,x+3*scale,my+mw),fill=colors["eye"])
    return pts

from silhouette_rig import draw_silhouette

def render_character(image,frame,origin,scale=1,palette=None,style='hoodie'):
    raw=frame.get("skeleton_override") or skeleton(frame)
    pts={k:transform(v,(origin[0],origin[1]+frame["root_y"]*scale),scale,frame["torso_rotation"],frame["facing"]) for k,v in raw.items()}
    draw_silhouette(image,pts,frame,scale,palette,style)
    return pts
