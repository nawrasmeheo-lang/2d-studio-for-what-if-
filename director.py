"""Deterministic offline Arabic/English story director; no API required."""
import re
from scene_engine import plan_scene

ACTIONS={
 "run":("run",("يركض","ركض","هرب","run","ran")),
 "jump":("jump",("قفز","يقفز","jump")),
 "attack":("attack",("هجم","يهاجم","ضرب","قاتل","attack","fight")),
 "hurt":("hurt",("أصيب","تألم","hurt")),
 "sit":("sit",("جلس","يجلس","sit")),
 "walk":("walk",("مشى","يمشي","walk")),
}
EXPRESSIONS={"angry":("غضب","غاضب","غاضبا","angry"),"scared":("خاف","خائف","scared"),"sad":("حزين","بكى","sad"),"happy":("فرح","ابتسم","happy"),"surprised":("تفاجأ","surprised")}
PLACES={"throne":("عرش","قصر","throne","palace"),"forest":("غابة","forest"),"city":("مدينة","شارع","city"),"dark":("ليل","ظلام","مظلم","night")}
def match(text,mapping,default):
    for key,value in mapping.items():
        words = value[1] if (isinstance(value,tuple) and len(value)==2
                             and isinstance(value[1],tuple)) else value
        if any(isinstance(word,str) and word in text for word in words):
            return key
    return default

def direct_story(text,seconds=4):
    if not text.strip(): raise ValueError("Story is empty")
    parts=[s.strip() for s in re.split(r"[.!؟?\n]+",text) if s.strip()]
    scenes=[]
    for line in parts:
        low=line.lower()
        action=match(low,ACTIONS,"idle")
        expression=match(low,EXPRESSIONS,"neutral")
        place=match(low,PLACES,"dark")
        mood="impact" if action in ("attack","hurt") else "tense" if expression in ("angry","scared") else "dark"
        end=(.65,.8) if action in ("run","walk","attack") else (.5,.8)
        scenes.append(plan_scene(place,seconds,[{"name":"hero","action":action,"expression":expression,"start":(.3,.8),"end":end}],mood))
    return scenes
