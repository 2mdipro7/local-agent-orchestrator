"""Rebuild original, MIT-licensed PNG symbols using only Python's standard library."""
from pathlib import Path
import math
import struct
import zlib

ROOT = Path(__file__).resolve().parent
NAMES = ('orchestrator', 'activity', 'models', 'skills', 'send', 'tasks', 'stop', 'artifact', 'review', 'connection')


def png(name, dark=False):
    size, scale = 96, 3
    bg = (23, 37, 54) if dark else (235, 248, 250)
    ink = (90, 224, 219) if dark else (5, 111, 121)
    shapes = []
    def line(a, b, width=4): shapes.append(('line', a, b, width))
    def circle(x, y, radius): shapes.append(('circle', (x, y), radius))
    def box(x, y, w, h):
        for a, b in [((x,y),(x+w,y)),((x+w,y),(x+w,y+h)),((x+w,y+h),(x,y+h)),((x,y+h),(x,y))]: line(a,b)
    if name == 'orchestrator':
        for x,y in [(28,27),(71,35),(42,74)]:
            line((48,48),(x,y),5); circle(x,y,9)
        circle(48,48,11)
    elif name == 'activity':
        for a,b in zip([(20,50),(33,50),(41,30),(52,68),(62,44)],[(33,50),(41,30),(52,68),(62,44),(77,44)]): line(a,b)
    elif name == 'models':
        for x,y in [(27,29),(63,29),(27,65),(63,65)]: box(x-8,y-8,16,16)
    elif name == 'skills':
        for a,b in [((22,25),(47,30)),((47,30),(73,25)),((22,25),(22,67)),((73,25),(73,67)),((22,67),(47,72)),((47,72),(73,67)),((47,30),(47,72))]: line(a,b)
    elif name == 'send':
        for a,b in [((21,25),(76,47)),((76,47),(21,71)),((21,71),(31,49)),((31,49),(21,25)),((31,49),(76,47))]: line(a,b)
    elif name == 'tasks':
        box(27,23,43,53)
        for y in [35,48,61]: circle(37,y,2); line((45,y),(60,y),3)
    elif name == 'stop': box(29,29,38,38)
    elif name == 'artifact':
        box(24,25,48,45); circle(37,38,5)
        for a,b in [((27,65),(43,49)),((43,49),(52,59)),((52,59),(61,48)),((61,48),(70,59))]: line(a,b,3)
    elif name == 'review':
        box(25,23,46,52)
        line((35,48),(45,58),5); line((45,58),(63,37),5)
    else:
        circle(27,48,9); circle(69,48,9); line((36,48),(60,48),5)
    def hit(x,y):
        for shape in shapes:
            if shape[0]=='circle':
                if math.hypot(x-shape[1][0],y-shape[1][1]) <= shape[2]: return True
            else:
                _,a,b,w=shape; dx=b[0]-a[0]; dy=b[1]-a[1]
                t=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
                if math.hypot(x-a[0]-t*dx,y-a[1]-t*dy)<=w/2: return True
        return False
    raw=bytearray()
    for y in range(size):
        raw.append(0)
        for x in range(size):
            colors=[]
            for sy in range(scale):
                for sx in range(scale):
                    xx=x+(sx+.5)/scale; yy=y+(sy+.5)/scale
                    outside=math.hypot(max(16-xx,0,xx-80),max(16-yy,0,yy-80))>13
                    colors.append((0,0,0,0) if outside else (*ink,255) if hit(xx,yy) else (*bg,255))
            raw.extend(round(sum(c[k] for c in colors)/len(colors)) for k in range(4))
    def chunk(kind,data): return struct.pack('!I',len(data))+kind+data+struct.pack('!I',zlib.crc32(kind+data)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!2I5B',size,size,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b'')


if __name__ == '__main__':
    folder=ROOT/'agenthub/assets/icons'
    folder.mkdir(parents=True,exist_ok=True)
    for name in NAMES:
        for dark in (False,True):
            (folder/(name+('-dark' if dark else '')+'.png')).write_bytes(png(name,dark))
    assets=ROOT/'plugin/assets'
    assets.mkdir(parents=True,exist_ok=True)
    for suffix in ('','-dark'):
        (assets/('icon'+suffix+'.png')).write_bytes((folder/('orchestrator'+suffix+'.png')).read_bytes())
