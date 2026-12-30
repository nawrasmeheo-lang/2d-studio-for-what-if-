"""Render an automatic contact sheet to inspect animation poses."""
from PIL import Image,ImageDraw
from character_engine import character_frame
from character_rig import render_character
from character_director import fight_sequence

def contact_sheet(output="character_preview.png",action="walk",count=12):
    cols=4; rows=(count+cols-1)//cols; cw,ch=240,190
    im=Image.new("RGB",(cols*cw,rows*ch),(35,39,49))
    d=ImageDraw.Draw(im)
    for i in range(count):
        x=(i%cols)*cw; y=(i//cols)*ch
        d.rectangle((x,y,x+cw-1,y+ch-1),outline=(70,75,90))
        d.line((x+15,y+155,x+cw-15,y+155),fill=(100,100,110))
        t=i/count
        d.text((x+10,y+8),f"{action} {t:.2f}",fill="white")
        render_character(im,character_frame(action,t), (x+cw//2,y+155),1.35)
    im.save(output)
    return output

if __name__=="__main__": contact_sheet()
