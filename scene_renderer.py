"""Pillow scene renderer for the automatic animation pipeline."""
import math
from PIL import Image, ImageDraw, ImageEnhance
from character_engine import character_frame
from character_locomotion import locomotion_frame
from character_rig import render_character
from character_dynamics import secondary
from character_face import apply_face
from character_combat import fight_frame
from character_engine import skeleton
from sprite_rig import SpriteRig
from dialogue_acting import dialogue_frame
from rig2d.playback import PerformancePlayer
from rig2d.motion_controller import MotionEvent
from scene_engine import camera_frame, actor_position, speech_level

def point(x,y,a,length):
    return (x+math.sin(a)*length,y+math.cos(a)*length)

def draw_actor(draw,x,y,scale,pose,ink=(225,220,205)):
    w=max(1,int(3*scale))
    head=(x,y-72*scale)
    draw.ellipse((x-10*scale,head[1]-10*scale,x+10*scale,head[1]+10*scale),outline=ink,width=w)
    neck=(x,y-60*scale); hip=(x,y-30*scale)
    draw.line((neck,hip),fill=ink,width=w)
    for i,(length,angle) in enumerate(zip((27,27,30,30),pose["angles"])):
        origin=neck if i<2 else hip
        elbow=point(*origin,angle,length*scale)
        end=point(*elbow,angle+(0.35 if i%2 else -0.35),length*scale)
        draw.line((origin,elbow,end),fill=ink,width=w,joint="curve")
    eye_y=head[1]-2*scale
    if pose["expression"]=="angry":
        draw.line((x+2*scale,eye_y-2*scale,x+7*scale,eye_y),fill=ink,width=w)
    else:
        draw.ellipse((x+4*scale,eye_y,x+6*scale,eye_y+2*scale),fill=ink)
    mouth=pose["mouth"]*5*scale
    draw.ellipse((x+2*scale,head[1]+3*scale,x+7*scale,head[1]+4*scale+mouth),fill=ink)

def fallback_background(size,kind="dark"):
    w,h=size
    im=Image.new("RGB",size,(25,29,38) if kind=="dark" else (68,83,97))
    d=ImageDraw.Draw(im)
    d.rectangle((0,h*0.78,w,h),fill=(35,32,31))
    for i in range(8):
        x=i*w/7
        d.polygon((x-35,h*.78,x,h*.4,x+40,h*.78),fill=(32,35,44))
    return im

def render_frame(scene,time,size=(640,360),background=None,sprite_rigs=None,mesh_players=None):
    w,h=size
    base=background.resize(size).convert("RGB") if background else fallback_background(size,scene["background"])
    draw=ImageDraw.Draw(base)
    for actor in scene["actors"]:
        x,y=actor_position(actor,time,scene["duration"])
        scale=min(w/640,h/360)
        def sample_actor(t):
            ax,_=actor_position(actor,t,scene["duration"])
            frame=character_frame(actor["action"],t,actor["expression"],speech_level(actor,t))
            frame["x"]=ax*w/scale
            return frame
        pose=locomotion_frame(sample_actor,time,actor["action"])
        if "combat" in actor:
            pose=fight_frame(time,actor["combat"]=="attacker",actor.get("hit_time",1.0))
        pose=secondary(pose,time,actor.get("impulses",()))
        pose=apply_face(pose,time,actor.get("emotions",()),actor.get("phonemes",()))
        pose=dialogue_frame(pose,time,actor.get("speech",()))
        player=(mesh_players or {}).get(actor.get("rig"))
        if player is not None:
            layer=player.frame(time,size,quality=2,safe=True)
            base.paste(layer,(0,0),layer)
            continue
        rig=(sprite_rigs or {}).get(actor.get("rig"))
        if rig is not None:
            pts=pose.get("skeleton_override") or skeleton(pose)
            rig.draw(base,pts,(x*w,y*h+pose["root_y"]*scale),scale)
        else:
            render_character(base,pose,(x*w,y*h),scale,actor.get("palette"),actor.get("style","hoodie"))
        draw=ImageDraw.Draw(base)
    cam=camera_frame(time,scene["duration"],scene["mood"])
    z=cam["zoom"]
    cropw,croph=int(w/z),int(h/z)
    cx=w/2+cam["offset_x"]*w; cy=h/2+cam["offset_y"]*h
    left=max(0,min(w-cropw,int(cx-cropw/2)))
    top=max(0,min(h-croph,int(cy-croph/2)))
    base=base.crop((left,top,left+cropw,top+croph)).resize(size,Image.Resampling.BICUBIC)
    return ImageEnhance.Brightness(base).enhance(cam["light"])

def transition(a,b,progress,kind="fade"):
    p=max(0,min(1,progress))
    if kind=="cut":
        return a if p<1 else b
    if kind=="fade":
        return Image.blend(a,b,p)
    if kind=="black":
        black=Image.new("RGB",a.size)
        return Image.blend(a,black,p*2) if p<.5 else Image.blend(black,b,(p-.5)*2)
    if kind=="wipe":
        out=a.copy()
        edge=int(a.width*p)
        if edge: out.paste(b.crop((0,0,edge,a.height)),(0,0))
        return out
    raise ValueError("Unknown transition")
