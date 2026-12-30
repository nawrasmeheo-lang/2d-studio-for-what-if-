"""Automatic silent demonstration; optionally supply dialogue WAV."""
import argparse
from pathlib import Path
from audio_engine import speech_cues
from scene_engine import plan_scene
from montage_engine import encode_scenes

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--voice")
    p.add_argument("--output",default="output/demo.mp4")
    args=p.parse_args()
    cues=speech_cues(args.voice) if args.voice else []
    duration=max(4,max((end for _,end,_ in cues),default=0))
    scenes=[
        plan_scene("dark",duration,[{"name":"king","action":"idle","expression":"angry","start":(.3,.8),"end":(.42,.8),"speech":cues}],"tense"),
        plan_scene("dark",4,[{"name":"king","action":"attack","expression":"angry","start":(.3,.8),"end":(.45,.8)},{"name":"guard","action":"run","expression":"scared","start":(.9,.8),"end":(.65,.8)}],"impact")
    ]
    result=encode_scenes(scenes,args.output,dialogue=[(args.voice,0)] if args.voice else [])
    print(result)

if __name__=="__main__": main()
