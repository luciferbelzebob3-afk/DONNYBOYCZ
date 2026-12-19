#!/usr/bin/env python3
"""Generate the four DARK SIGNAL cinematic Flipper animations and the car views.

The cinematic scenes share the look of DB_DS_*: black stage under the 13-row
status bar, white line art, DONNY BOY in his hood taken from DB_DS_Kapuce and
a short capital label on the bottom row. Each loops seamlessly over 16 frames.
"""
import math
import sys
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/dolphin/external"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from donny_theme_assets import FONT  # noqa: E402  the 5x7 alphabet of DB_DS_*

W, H = 128, 64
FRAMES = 16
TOP = 13                      # rows reserved for the status bar
BLACK, WHITE = 0, 255
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
LABEL_Y = 56                  # same baseline as TEMNY SIGNAL in DB_DS_Kapuce


def lit(x, y, level):
    """Ordered 4x4 dither: True when a pixel of brightness 0..1 is white."""
    return level * 16 > BAYER[y & 3][x & 3] + 0.5


def blank():
    im = Image.new("1", (W, H), BLACK)
    ImageDraw.Draw(im).rectangle((0, 0, W - 1, TOP - 1), fill=WHITE)
    return im, ImageDraw.Draw(im)


def label(im, text, x=None):
    width = sum(len(FONT[c][0]) + 1 for c in text) - 1
    x = (W - width) // 2 if x is None else x
    for c in text:
        for yy, row in enumerate(FONT[c]):
            for xx, bit in enumerate(row):
                if bit == "1":
                    im.putpixel((x + xx, LABEL_Y + yy), WHITE)
        x += len(FONT[c][0]) + 1


def donny():
    """DONNY BOY from DB_DS_Kapuce frame 0, plus a mask of his solid silhouette."""
    src = Image.open(OUT / "DB_DS_Kapuce_128x64" / "frame_0.png").convert("1")
    sprite = src.crop((42, 18, 88, 55))
    sw, sh = sprite.size
    # Everything not reachable from the border without crossing a white pixel is inside him.
    outside = set()
    todo = [(x, y) for x in range(sw) for y in (0, sh - 1)] + [(x, y) for y in range(sh) for x in (0, sw - 1)]
    while todo:
        p = todo.pop()
        if p in outside or not (0 <= p[0] < sw and 0 <= p[1] < sh) or sprite.getpixel(p):
            continue
        outside.add(p)
        x, y = p
        todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    mask = Image.new("1", (sw, sh), 0)
    for y in range(sh):
        for x in range(sw):
            if (x, y) not in outside:
                mask.putpixel((x, y), 255)
    return sprite, mask


SPRITE, MASK = donny()


def put_donny(im, x, y):
    im.paste(BLACK, (x, y), MASK)
    im.paste(WHITE, (x, y), SPRITE)


def tunnel(i):
    """Signal tunnel: frames rush past DONNY BOY standing at its mouth."""
    im, d = blank()
    cx, cy = 64, 33
    for k in range(6):
        z = ((k + i / FRAMES * 2) % 6) / 6          # 0 far .. 1 near; two rings per loop
        s = 0.06 + 0.94 * z ** 2.2
        hw, hh = round(4 + 70 * s), round(2 + 26 * s)
        box = (cx - hw, cy - hh, cx + hw, cy + hh)
        if box[1] >= TOP:
            d.rounded_rectangle(box, radius=max(1, hh // 4), outline=WHITE)
        else:
            # Near rings leave the stage: draw only their sides.
            d.line((box[0], max(TOP + 1, box[1]), box[0], min(54, box[3])), fill=WHITE)
            d.line((box[2], max(TOP + 1, box[1]), box[2], min(54, box[3])), fill=WHITE)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        d.line((cx + sx * 4, cy + sy * 2, cx + sx * 74, cy + sy * 28), fill=WHITE)
    # Chevrons from DB_DS_Kapuce pulse outward on both sides.
    phase = (i // 2) % 4
    for n in range(3):
        if n <= phase:
            ox = 6 + n * 6
            d.line((ox + 4, 27, ox, 31, ox + 4, 35), fill=WHITE)
            d.line((W - 1 - ox - 4, 27, W - 1 - ox, 31, W - 1 - ox - 4, 35), fill=WHITE)
    d.rectangle((0, 55, W - 1, H - 1), fill=BLACK)
    put_donny(im, 41, 18)
    label(im, "PRULET SIGNALEM")
    return im


def cube(i):
    """DONNY BOY decodes a rotating data cube."""
    im, d = blank()
    put_donny(im, 2, 18)
    a = i * (math.tau / 4) / FRAMES               # a quarter turn; a cube repeats after it
    tilt = 0.5
    pts = []
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                X = x * math.cos(a) + z * math.sin(a)
                Z = -x * math.sin(a) + z * math.cos(a)
                Y = y * math.cos(tilt) - Z * math.sin(tilt)
                Z = y * math.sin(tilt) + Z * math.cos(tilt) + 4.0
                pts.append((X, Y, Z))
    cx, cy = 90, 30
    proj = [(cx + p[0] * 52 / p[2], cy + p[1] * 52 / p[2]) for p in pts]
    edges = [(0, 1), (0, 2), (0, 4), (1, 3), (1, 5), (2, 3), (2, 6), (3, 7), (4, 5), (4, 6), (5, 7), (6, 7)]
    far = max(range(8), key=lambda k: pts[k][2])
    for e in edges:
        (x0, y0), (x1, y1) = proj[e[0]], proj[e[1]]
        if far in e:      # hidden edges are dotted
            steps = int(max(abs(x1 - x0), abs(y1 - y0)))
            for s in range(0, steps + 1, 2):
                im.putpixel((round(x0 + (x1 - x0) * s / steps), round(y0 + (y1 - y0) * s / steps)), WHITE)
        else:
            d.line((x0, y0, x1, y1), fill=WHITE)
    for k in range(8):
        if k != far:
            x, y = proj[k]
            d.rectangle((round(x) - 1, round(y) - 1, round(x) + 1, round(y) + 1), fill=WHITE)
    # Bits stream from his hand into the cube.
    for n in range(4):
        t = ((n + i / 4) % 4) / 4
        x = round(46 + t * 26)
        y = round(43 - t * 9)
        d.rectangle((x, y, x + 1, y + 1), fill=WHITE)
    label(im, "DEKODUJI DATA")
    return im


def planet(i):
    """A ringed planet with a satellite answering DONNY BOY's call."""
    im, d = blank()
    a = i * math.tau / FRAMES
    for k, (x, y) in enumerate(((60, 16), (75, 44), (121, 18), (117, 50), (66, 30), (126, 36))):
        if (k + i) % 6:
            im.putpixel((x, y), WHITE)
    cx, cy, r = 96, 33, 12
    tilt = 0.3

    def ring_xy(t, rad):
        return cx + rad * math.cos(t), cy + rad * math.sin(t) * tilt - rad * math.cos(t) * 0.1

    def ring(front):
        for rad in (18, 21):
            pts = [ring_xy(math.pi * s / 90 + (0 if front else math.pi), rad) for s in range(91)]
            d.line(pts, fill=WHITE)

    sx, sy = ring_xy(a + math.pi, 26)
    sat_front = math.sin(a + math.pi) > 0

    def satellite():
        x, y = round(sx), round(sy)
        d.rectangle((x - 1, y - 1, x + 1, y + 1), fill=WHITE)
        d.line((x - 4, y, x - 2, y), fill=WHITE)
        d.line((x + 2, y, x + 4, y), fill=WHITE)

    if not sat_front:
        satellite()
    ring(front=False)
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            nx, ny = (x - cx) / r, (y - cy) / r
            q = 1 - nx * nx - ny * ny
            if q < 0:
                continue
            nz = math.sqrt(q)
            lon = math.atan2(nx, nz) + a
            shade = max(0.0, -0.55 * nx - 0.45 * ny + 0.7 * nz)
            band = 0.6 + 0.4 * math.sin(3 * lon + 2 * ny)
            im.putpixel((x, y), WHITE if lit(x, y, shade * band * 1.2) else BLACK)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=WHITE)
    ring(front=True)
    if sat_front:
        satellite()
    # Signal arcs travel from DONNY BOY toward the planet.
    for n in range(2):
        rr = 6 + ((i * 2 + n * 8) % 16)
        d.arc((44 - rr, 30 - rr, 44 + rr, 30 + rr), -35, 35, fill=WHITE)
    d.rectangle((0, 55, W - 1, H - 1), fill=BLACK)
    put_donny(im, 2, 18)
    label(im, "SATELIT SPOJEN")
    return im


def city(i):
    """DONNY BOY on a rooftop while the night city slides past."""
    im, d = blank()
    d.ellipse((108, 15, 117, 24), fill=WHITE)
    d.ellipse((105, 13, 114, 22), fill=BLACK)
    horizon = 52

    def row(period, seed, lo, hi, solid):
        tile = Image.new("1", (period, H), BLACK)
        mask = Image.new("1", (period, H), 0)
        td, md = ImageDraw.Draw(tile), ImageDraw.Draw(mask)
        x, n = 0, 0
        while x < period:
            k = (n * 7 + seed) % 13
            w = min(9 + (k % 3) * 4, period - x)
            top = horizon - (lo + (k * 5) % (hi - lo))
            md.rectangle((x, top, x + w - 2, horizon), fill=255)
            if solid:
                td.rectangle((x, top, x + w - 2, horizon), outline=WHITE)
                for wy in range(top + 3, horizon - 2, 4):
                    for wx in range(x + 2, x + w - 3, 3):
                        if (wx * 13 + wy * 7 + n) % 5 < 2:
                            td.point((wx, wy), fill=WHITE)
                if k % 4 == 0:
                    td.line((x + 2, top - 4, x + 2, top), fill=WHITE)
            else:
                for yy in range(top, horizon + 1):
                    for xx in range(x, x + w - 1):
                        if lit(xx, yy, 0.19):
                            td.point((xx, yy), fill=WHITE)
            x += w
            n += 1
        return tile, mask

    far, far_mask = row(64, 3, 16, 30, False)
    for ox in range(-((i * 4) % 64), W, 64):
        im.paste(far, (ox, 0), far_mask)
    near, near_mask = row(128, 2, 6, 19, True)
    for ox in (-((i * 8) % 128), 128 - ((i * 8) % 128)):
        im.paste(near, (ox, 0), near_mask)
    # Rooftop with a blinking antenna next to him.
    d.rectangle((30, 49, 97, 54), fill=BLACK, outline=WHITE)
    d.line((92, 49, 92, 36), fill=WHITE)
    d.line((89, 40, 95, 40), fill=WHITE)
    if i % 4 < 2:
        d.rectangle((91, 34, 93, 36), fill=WHITE)
        d.arc((86, 29, 98, 41), -60, 60, fill=WHITE)
    d.rectangle((0, 55, W - 1, H - 1), fill=BLACK)
    put_donny(im, 41, 18)
    label(im, "NOCNI MESTO")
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
