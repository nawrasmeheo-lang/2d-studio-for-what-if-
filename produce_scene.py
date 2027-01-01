"""Command-line scene-manifest production without manual animation editing."""
import argparse
import json
from pathlib import Path
from rig2d.scene_manifest import load_scene,safe_path
from rig2d.environment_render import EnvironmentRenderer
from rig2d.character import load_character
from rig2d.playback import PerformancePlayer
from rig2d.scene_production import produce_scene

def produce_manifest(scene_path,output,viewport=(640,360),fps=24,quality=2,safe=True,music=None,render_engine=None):
    scene_path=Path(scene_path).resolve()
    data=json.loads(scene_path.read_text(encoding="utf-8"))
    env_manifest=safe_path(scene_path.parent,data["environment"])
    scene=load_scene(scene_path)
    root=env_manifest.parent
    renderer=EnvironmentRenderer(root)
    players={}
    for actor in scene.actors:
        character_path=safe_path(root,actor.asset)
        players[actor.id]=PerformancePlayer(load_character(character_path),events=actor.motion,
                                            face_events=actor.face_events,
                                            chain_bindings=actor.chain_bindings,
                                            phonemes=actor.phonemes,
                                            ik_events=actor.ik_events,
                                            attachment_points=actor.attachment_points)
    return produce_scene(scene,renderer,players,output,viewport,fps,music=music,quality=quality,safe=safe,render_engine=render_engine)

def main():
    parser=argparse.ArgumentParser(description="Produce a universal 2D scene manifest as MP4")
    parser.add_argument("scene")
    parser.add_argument("--output",default="output/scene.mp4")
    parser.add_argument("--fps",type=int,default=24)
    parser.add_argument("--width",type=int,default=640)
    parser.add_argument("--height",type=int,default=360)
    parser.add_argument("--quality",type=int,default=2)
    parser.add_argument("--music")
    args=parser.parse_args()
    result=produce_manifest(args.scene,args.output,(args.width,args.height),args.fps,args.quality,music=args.music)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":main()
