"""The theatre, organ, statues, instruments and seating."""
from math import sin, cos, pi, atan2, degrees, radians
from shapes import lathe, cyl, ball, box, tube

WOOD, DARK, GOLD, GILT = (.6,.29,.11,1), (.09,.07,.05,1), (.85,.68,.35,1), (.55,.34,.09,1)
BLACK, WHITE, SILVER = (.04,.04,.05,1), (.96,.95,.9,1), (.8,.83,.88,1)
RED, MARBLE, WARM, COOL = (.55,.11,.09,1), (.92,.9,.85,1), (1,.89,.65,1), (1,1,1,1)

def put(parent, shape, color, x, y, z, sx=1, sy=1, sz=1, rx=0, rz=0, ry=0):
    shape.reparentTo(parent); shape.setColor(color); shape.setPos(x, y, z); shape.setScale(sx, sy, sz)
    # angles are in radians about the Y-up x, y and z axes
    if rx or ry or rz: shape.setHpr(degrees(rz), degrees(rx), degrees(ry))
    return shape

def theatre(root, lit):
    s = root.attachNewNode('static')
    put(s, cyl(15,15,.6,64), (.36,.2,.1,1), 0,-.3,-2); put(s, cyl(15.3,15.3,2.6,64), (.7,.28,.1,1), 0,-1.9,-2)
    put(s, box(60,.2,50), (.2,.09,.06,1), 0,-3.3,8)
    put(s, tube([(cos(i/64*2*pi)*15.2, -.5, -2+sin(i/64*2*pi)*15.2) for i in range(65)], .14), GOLD, 0,0,0)
    for k, (r, z) in enumerate([(19,3),(17,-2),(15,-7),(13,-11)]):
        arc = lambda o: [(cos(i/40*pi)*(r+o), 5+sin(i/40*pi)*(r+o)*.6, z+.15) for i in range(41)]
        put(s, tube(arc(1.15), 1.1), GILT, 0,0,-.9)
        for o in (0, 2.3): put(s, tube(arc(o), .2), GOLD, 0,0,0)
        for i in range(1, 46-k*4):
            a = i/(46-k*4)*pi
            for o in (.55, 1.7): put(lit, ball(6), WARM, cos(a)*(r+o), 5+sin(a)*(r+o)*.6, z+.5, .14,.14,.14)
        for x in (-r-1.15, r+1.15):
            put(s, box(2.3,8,.5), GILT, x,1,z); put(s, box(2.6,.5,.8), GOLD, x,5,z)
    for side in (-1, 1):
        g = s.attachNewNode('gallery'); g.setPos(side*17, 0, 3); g.setR(0); g.setH(0)
        turn = -side*1.15
        def at(x, z): return side*17 + x*cos(turn) + z*sin(turn), 3 - x*sin(turn) + z*cos(turn)
        def slab(w, h, d, color, x, y, z):
            px, pz = at(x, z); n = s.attachNewNode('t'); n.setPos(px, y, pz)
            b = box(w, h, d); b.reparentTo(n); b.setColor(color)
            n.setQuat(yaw(turn))
        slab(13,6,.3, RED, 0,1.5,-1.2); slab(13.4,1.5,1.6, GILT, 0,-1.6,0); slab(13.4,2,1.6, GILT, 0,5.4,0)
        for y in (-.8, 4.35, 6.5): slab(13.8,.3,1.9, GOLD, 0,y,0)
        for i in range(5):
            x, z = at(-6.3+i*3.15, .5); put(s, cyl(.3,.36,5), GILT, x,1.8,z); put(lit, ball(), WARM, x,4.7,z+.3, .16,.16,.16)
    for x, w in ((-7,6), (0,8), (7,6)):
        for k in range(4):
            pts = [(x+(i/12-.5)*w, 11.6-k*.25-sin(i/12*pi)*(.8+k*.45), -10.6+k*.05) for i in range(13)]
            put(s, tube(pts, .07 if k == 3 else .22), GOLD if k == 3 else RED, 0,0,0)
    for r in range(4):
        for i in range(29):
            x = -18 + i*1.25
            if abs(x) < 1.3: continue
            z, y = 15+r*2+x*x*.008, -2.7+r*.15
            put(s, box(1,1.1,.25), RED, x,y+.5,z+.5); put(s, box(1,.25,.9), RED, x,y,z)
    # organ with bright white New Year lights
    for i in range(-12, 13):
        h = 5+4*cos(i/8)+(1 if i % 3 == 0 else 0); put(s, cyl(.27,.27,h), GOLD, i*.65, h/2+.4, -13)
    put(s, box(17,1.2,1.2), WOOD, 0,.6,-12.8)
    def bulb(x, y, z, size=.09): put(lit, ball(6), COOL, x,y,z, size,size,size)
    for r in range(4):
        for i in range(101): bulb(-10+i*.2, 11.8-r*2.6-abs(sin(i/100*pi*5))*.8, -12.3)
    for x in (-10, -9.3, 9.3, 10):
        for j in range(39): bulb(x+sin(j*1.5)*.15, .3+j*.3, -12.3)
    for i in range(91): bulb(cos(i/90*pi)*11, sin(i/90*pi)*5+9, -13, .12)
    for side in (-1, 1): statue(s, side)
    put(s, box(1.8,.4,1.4), WOOD, 0,.2,8); put(s, box(.9,.6,.05), BLACK, 0,1.4,8.5, rx=.4)
    s.flattenStrong(); lit.flattenStrong()

def yaw(a):
    from panda3d.core import Quat, Vec3
    q = Quat(); q.setFromAxisAngle(degrees(a), Vec3(0,1,0)); return q

def statue(root, side):
    g = root.attachNewNode('statue'); g.setPos(side*12.6, 0, 6); g.setQuat(yaw(-side*.35))
    put(g, box(2.2,.3,2.2), GOLD, 0,.15,0); put(g, box(1.8,1.4,1.8), MARBLE, 0,1,0); put(g, box(2.1,.25,2.1), GOLD, 0,1.82,0)
    put(g, lathe([(0,0),(.85,0),(.7,.4),(.45,1.4),(.33,2),(.42,2.5),(.45,2.75),(.14,2.98),(.12,3.15)], 32), MARBLE, 0,1.95,0)
    put(g, ball(20), MARBLE, 0,5.4,0, .3,.36,.3); put(g, ball(20), MARBLE, 0,5.5,-.12, .34,.34,.3)
    put(g, tube([(cos(i/24*2*pi)*.33, 5.75, sin(i/24*2*pi)*.33) for i in range(25)], .035), GOLD, 0,0,0)
    for h in (-1, 1): put(g, tube([(h*.4,4.6,0),(h*.55,3.9,.25),(h*.08,4.1,.55)], .11), MARBLE, 0,0,0)
    bone = [(side*.2,4.5),(side*.9,5.9),(side*1.7,6.4),(side*2.5,5.9)]
    put(g, tube([(x,y,-.4) for x,y in bone], .13), MARBLE, 0,0,0)
    for row in range(3):
        for i in range(13):
            u = i/12*3; k = min(int(u), 2); f = u-k
            x, y = (bone[k][j]*(1-f)+bone[k+1][j]*f for j in (0,1))
            ln, tilt = (.5+i*.1)*(1-row*.27), side*(.15+i*.03)
            put(g, ball(), MARBLE, x+sin(tilt)*ln, y-cos(tilt)*ln, -.45+row*.09, .14,ln,.05, rz=tilt)

def instrument(g, kind):
    if kind in ('v1','v2','va','vc','bass'):
        b = g.attachNewNode('b'); b.setScale({'bass':1.55,'vc':1.22,'va':1}.get(kind,.9))
        put(b, ball(), WOOD, 0,.5,0, .42,.45,.13); put(b, ball(), WOOD, 0,1.05,0, .32,.35,.12)
        put(b, box(.1,1,.08), DARK, 0,1.65,.08); put(b, ball(), WOOD, 0,2.18,.08, .09,.11,.09); put(b, box(.04,1.7,.02), SILVER, 0,1.05,.18)
    elif kind in ('flute','piccolo','oboe','clarinet','bassoon'):
        flat = kind in ('flute','piccolo')
        put(g, cyl(.07,.09,2.2 if kind == 'bassoon' else 1.5), SILVER if flat else DARK, 0,1.3,0, rz=1.45 if flat else .15)
    elif kind in ('horn','trumpet','trombone','tuba'):
        put(g, cyl(.07,.07,1.3), GOLD, 0,1.3,0, rz=pi/2); put(g, cyl(.45,.07,.6), GOLD, .9,1.3,0, rz=-pi/2)
        r = .45 if kind in ('horn','tuba') else .25
        put(g, tube([(cos(i/24*2*pi)*r, 1.15+sin(i/24*2*pi)*r, 0) for i in range(25)], .07), GOLD, 0,0,0)
    elif kind == 'timpani':
        for x in (-.6,.6): put(g, ball(16), (.71,.4,.18,1), x,.75,0, .55,.5,.55); put(g, cyl(.56,.56,.06,24), WHITE, x,1.02,0)
    elif kind == 'perc':
        put(g, cyl(.8,.8,.6,24), WHITE, 0,1,0, rx=pi/2); put(g, cyl(.04,.04,1), SILVER, 0,.5,0)
    elif kind == 'piano':
        put(g, box(3.2,.45,1.4), BLACK, 0,1.2,-.4); put(g, cyl(1.2,1.2,.45,32), BLACK, -.35,1.2,-1.6)
        put(g, box(3,.12,.45), WHITE, 0,1.35,.5)
        for i in range(20):
            if i % 7 not in (2,6): put(g, box(.07,.08,.26), BLACK, -1.4+i*.145,1.44,.4)
        for x, z in ((-1.4,.1),(1.4,.1),(-.6,-2.2)): put(g, cyl(.1,.07,1), BLACK, x,.5,z)
    elif kind == 'harp':
        put(g, cyl(.1,.1,3), GOLD, -.6,1.5,0); put(g, box(1.8,.15,.15), GOLD, .1,2.7,0, rz=-.2); put(g, box(.2,2.8,.25), WOOD, .25,1.3,0, rz=-.62)
        for i in range(8): put(g, box(.015,2.4-i*.24,.015), SILVER, -.45+i*.17,1.45+i*.09,0)
    else: put(g, box(2,.9,.8), WOOD, 0,.6,0); put(g, box(1.8,.1,.35), WHITE, 0,1.1,.35)

# key: name, players, radii, from angle, to angle
SEC = {'v1':('First violins',16,[3.2,4.8,6.4,8,9.6],180,130),'v2':('Second violins',14,[3.2,4.8,6.4,8,9.6],130,90),
 'va':('Violas',12,[3.2,4.8,6.4,8,9.6],90,50),'vc':('Cellos',10,[3.2,4.8,6.4,8],50,0),'bass':('Double basses',8,[9.6,11],48,0),
 'piccolo':('Piccolo',1,[11],132,124),'flute':('Flutes',2,[11],122,106),'oboe':('Oboes',2,[11],102,86),'clarinet':('Clarinets',2,[12.5],108,92),
 'bassoon':('Bassoons',2,[12.5],86,70),'horn':('French horns',4,[12.5],140,112),'trumpet':('Trumpets',3,[14],108,88),'trombone':('Trombones',3,[14],84,64),
 'tuba':('Tuba',1,[14],58,52),'timpani':('Timpani',1,[15],98,82),'perc':('Percussion',3,[13.2],150,128),'harp':('Harp',1,[11],158,150)}

def seating(root):
    secs = {}
    def seat(key, x, z, scale):
        sec = secs[key]; g = root.attachNewNode('seat'); g.setPos(x,0,z); g.setScale(scale)
        if key != 'piano': g.setQuat(yaw(atan2(-x, 8-z)))
        c = g.attachNewNode('chair'); off = 1.6 if key == 'piano' else 0
        put(c, box(.85,.12,.8), RED, 0,.55,-.45+off); put(c, box(.85,.8,.1), RED, 0,1.15,-.85+off)
        for a in (-.37,.37):
            for b in (-.8,-.1): put(c, cyl(.045,.045,.55,6), GOLD, a,.27,b+off)
        if key not in ('piano','timpani','perc','harp'):
            put(c, cyl(.03,.03,1.1,6), SILVER, 0,.55,.75); put(c, box(.8,.5,.04), BLACK, 0,1.2,.75, rx=-.4)
        c.flattenStrong()
        m = g.attachNewNode('player'); instrument(m, key); m.flattenStrong(); sec['players'].append(m); sec['spots'].append((x,z))
    for key, (label, n, radii, a0, a1) in SEC.items():
        secs[key] = dict(label=label, players=[], spots=[]); left = n
        for r in radii:
            count = min(left, max(1, int(r*radians(a0-a1)/1.15)))
            for i in range(count):
                a = radians(a0-(a0-a1)*(i+.5)/count)
                seat(key, cos(a)*r, 8-sin(a)*r, .75 if key in ('perc','timpani') else .6)
            left -= count
            if not left: break
    for key, label, x, z, sc in (('piano','Piano',0,10.8,.7), ('keys','Keys and other',7.5,9,.6)):
        secs[key] = dict(label=label, players=[], spots=[]); seat(key, x, z, sc)
    return secs
