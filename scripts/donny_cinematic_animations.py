#!/usr/bin/env python3
"""Generate four 1-bit pseudo-3D cinematic Flipper animations and correct car views."""
import math
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/dolphin/external"
W, H = 128, 64
FRAMES = 16

def project(x, y, z, frame):
    # Perspective projection from a moving camera.
    depth = max(0.35, z)
    scale = 34.0 / depth
    return (round(64 + x * scale), round(31 + y * scale))

def line3(d, points, frame, fill=0, width=1):
    d.line([project(x,y,z,frame) for x,y,z in points], fill=fill, width=width)

def tunnel(i):
    im=Image.new("1",(W,H),255); d=ImageDraw.Draw(im)
    # Rings keep a fixed world size and travel toward the camera, so they grow.
    # One loop advances exactly one ring spacing, which makes frame 15 -> 0 seamless.
    cx,cy,rings=64,39,6
    def p(x,y,z):
        return (round(cx+x*24/z), round(cy+y*24/z))
    for k in range(rings):
        z=1.0+((k+1-i/FRAMES)%rings)*0.9
        pts=[p(-1.65,-1.0,z),p(1.65,-1.0,z),p(1.65,1.0,z),p(-1.65,1.0,z)]
        d.line(pts+[pts[0]],fill=0,width=1)
    for x,y in ((-1.65,-1.0),(1.65,-1.0),(1.65,1.0),(-1.65,1.0)):
        d.line((p(x,y,1.0),p(x,y,6.4)),fill=0)
    d.ellipse((cx-2,cy-2,cx+2,cy+2),outline=0)
    return im

def cube(i):
    im=Image.new("1",(W,H),255); d=ImageDraw.Draw(im)
    a=i*math.tau/FRAMES
    verts=[]
    for z in (-1,1):
        for y in (-1,1):
            for x in (-1,1):
                X=x*math.cos(a)-z*math.sin(a)
                Z=x*math.sin(a)+z*math.cos(a)
                Y=y*math.cos(a*0.7)-Z*math.sin(a*0.7)
                ZZ=y*math.sin(a*0.7)+Z*math.cos(a*0.7)+4.2
                verts.append(project(X*0.9,Y*0.9,ZZ,i))
    edges=[(0,1),(0,2),(0,4),(1,3),(1,5),(2,3),(2,6),(3,7),(4,5),(4,6),(5,7),(6,7)]
    for a0,b0 in edges:d.line((verts[a0],verts[b0]),fill=0,width=2)
    d.ellipse((59,27,69,37),outline=0)
    return im

def planet(i):
    im=Image.new("1",(W,H),255); d=ImageDraw.Draw(im)
    a=i*math.tau/FRAMES
    mx=64+46*math.cos(a); my=39+11*math.sin(a)
    behind=math.sin(a)<0
    def moon():
        d.ellipse((round(mx-4),round(my-4),round(mx+4),round(my+4)),fill=0)
        d.ellipse((round(mx-2),round(my-2),round(mx+2),round(my+2)),fill=1)
    if behind:
        moon()
    # Back half of the orbit, then the planet disc hides whatever is behind it.
    d.arc((18,28,110,50),180,360,fill=0)
    d.ellipse((43,18,85,60),fill=1,outline=0,width=2)
    d.arc((45,20,83,58),190,350,fill=0,width=2)
    d.arc((18,28,110,50),0,180,fill=0)
    if not behind:
        moon()
    for x,y in [(13,17),(108,16),(18,58),(111,58),(30,22),(98,61)]:
        d.point((x,y),fill=0)
    return im

def city(i):
    im=Image.new("1",(W,H),255); d=ImageDraw.Draw(im)
    shift=(i*5)%24
    # Deep parallax skyline, moving toward the viewer.
    for layer,(base,step) in enumerate(((40,19),(48,15),(57,12))):
        for n in range(-1,11):
            x=n*step-(shift*(layer+1)//3)
            height=8+((n*7+layer*11)%18)
            d.rectangle((x,base-height,x+step-3,base),outline=0)
            for wy in range(base-height+3,base-2,5):
                for wx in range(x+3,x+step-4,5):
                    if (wx+wy+i)%3:d.point((wx,wy),fill=0)
    # Camera dolly: converging road markings.
    d.polygon([(49,40),(79,40),(127,63),(0,63)],outline=0)
    d.line((64,41,64,63),fill=0)
    for n in range(4):
        y=43+n*6
        half=1+n*2
        d.line((64-half,y,64+half,y),fill=0)
    return im

def car(i):
    im=Image.new("1",(W,H),255); d=ImageDraw.Draw(im)
    # Eight-frame orbit: frontal three-quarter -> rear three-quarter.
    rear=i>=4
    d.line((0,56,127,56),fill=0)
    d.ellipse((17,47,111,60),outline=0)
    if not rear:
        # Front: sloped bonnet, windscreen, grille and paired headlights.
        d.polygon([(28,42),(40,29),(87,29),(101,42),(109,49),(20,49)],outline=0)
        d.polygon([(43,31),(84,31),(94,41),(34,41)],outline=0)
        d.line((28,42,100,42),fill=0)
        d.rectangle((48,44,79,49),outline=0)
        d.line((54,46,73,46),fill=0)
        d.rectangle((23,42,35,46),fill=0)
        d.rectangle((93,42,105,46),fill=0)
        d.polygon([(39,50),(88,50),(82,56),(45,56)],outline=0)
    else:
        # Rear: trunk lid, rear glass, boot seam, tail lamps and plate.
        d.polygon([(20,44),(31,33),(96,33),(108,44),(111,50),(17,50)],outline=0)
        d.polygon([(38,35),(89,35),(97,43),(30,43)],outline=0)
        d.line((24,44,104,44),fill=0)
        d.rectangle((22,44,36,49),fill=0)
        d.rectangle((92,44,106,49),fill=0)
        d.rectangle((51,45,77,49),outline=0)
        d.line((42,50,85,50),fill=0)
    # Spinning hubs, so the four frames of each view are not identical.
    spin=i*math.pi/8
    for x in (34,91):
        d.ellipse((x-8,48,x+8,63),outline=0,width=2)
        d.ellipse((x-4,52,x+4,60),outline=0)
        for off in (0,math.pi/2):
            dx=round(3*math.cos(spin+off)); dy=round(3*math.sin(spin+off))
            d.line((x-dx,56-dy,x+dx,56+dy),fill=0)
    return im

SCENES = {
 "DB_Cinema_Tunel_128x64": (tunnel, 8),
 "DB_Cinema_Kostka_128x64": (cube, 8),
 "DB_Cinema_Planeta_128x64": (planet, 8),
 "DB_Cinema_Mesto_128x64": (city, 8),
}

def write_scene(name, fn, fps):
    folder=OUT/name; folder.mkdir(parents=True,exist_ok=True)
    for p in folder.glob("frame_*.png"):p.unlink()
    for i in range(FRAMES):
        im=fn(i)
        assert im.size==(W,H) and im.mode=="1"
        # verify_animations.py requires the status bar rows to stay empty.
        assert im.crop((0,0,W,13)).getextrema()==(255,255), f"{name}/{i} kresli do stavoveho radku"
        im.save(folder/f"frame_{i}.png",optimize=False)
    (folder/"meta.txt").write_text(
        "Filetype: Flipper Animation\nVersion: 1\n\n"
        f"Width: {W}\nHeight: {H}\nPassive frames: {FRAMES}\nActive frames: 0\n"
        "Frames order: "+" ".join(map(str,range(FRAMES)))+"\n"
        f"Active cycles: 0\nFrame rate: {fps}\nDuration: 12\nActive cooldown: 0\n\nBubble slots: 0\n"
    )

def main():
    for name,(fn,fps) in SCENES.items():write_scene(name,fn,fps)
    folder=OUT/"DB_Auto_Noc_128x64"
    for i in range(8):car(i).save(folder/f"frame_{i}.png",optimize=False)

if __name__=="__main__":main()
