"""The Gothic cathedral: pointed arches, stained glass, back screen and bells."""
from math import sin, cos, pi, radians
from panda3d.core import CardMaker
from shapes import lathe, cyl, ball, box, tube
from stage import put

STONE, SHADE, TRIM = (.34,.33,.36,1), (.2,.19,.23,1), (.52,.49,.47,1)
WOOD, BRASS, CANDLE = (.22,.12,.07,1), (.72,.53,.22,1), (1,.76,.36,1)
GLASS = [(.75,.08,.12,1), (.1,.25,.85,1), (.95,.65,.1,1), (.1,.55,.3,1), (.5,.15,.65,1)]

def arch(w, h, z, rise=.55):
    right = [(-w+2*w*cos(a), h+2*w*sin(a)*rise, z) for a in (radians(i*3) for i in range(21))]
    return [(w, -.5, z)] + right + [(-x, y, z) for x, y, _ in reversed(right[:-1])] + [(-w, -.5, z)]

def build(root, lit):
    s = root.attachNewNode('stone')
    floor = root.attachNewNode('floor')
    for i in range(-9, 10):
        for j in range(-8, 8):
            put(floor, box(2,.5,2), TRIM if (i+j) % 2 else SHADE, i*2, -.26, j*2)
    for w, z in ((19,3), (16.8,-3), (14.6,-8), (12.4,-13)):
        for d, r, c in ((0,.55,STONE), (.8,.3,TRIM), (-.7,.22,SHADE)):
            put(s, tube(arch(w+d, 5, z+abs(d)*.3), r), c, 0,0,0)
        for x in (-w, w):
            put(s, box(2,1,2), SHADE, x,.5,z); put(s, box(1.8,.5,1.8), TRIM, x,5,z)
            for a in range(4): put(s, cyl(.24,.24,5), STONE, x+cos(a*pi/2)*.6, 2.5, z+sin(a*pi/2)*.6)
    for x in (-8, 0, 8):
        put(s, tube([(x*1.9, 15, 3), (x*.8, 19-abs(x)*.25, -5), (x, 13, -13)], .2), SHADE, 0,0,0)
    put(s, box(27,17,.4), SHADE, 0,7,-14)
    # stained glass lancets on both sides of the screen
    for side in (-1, 1):
        for k, x in enumerate((9.4, 11.6)):
            for row in range(9):
                for col in (-1, 1):
                    put(lit, box(.62,.8,.1), GLASS[(row+k*2+col+side) % 5], side*x+col*.34, 2+row*.86, -13.7)
            frame = [(side*x-.8, 1.4, -13.5), (side*x-.8, 9.6, -13.5), (side*x, 11.4, -13.5), (side*x+.8, 9.6, -13.5), (side*x+.8, 1.4, -13.5)]
            put(s, tube(frame, .17), TRIM, 0,0,0)
    # rose window above the screen
    cy = 13.4
    for i in range(16):
        a = i/16*2*pi
        put(lit, ball(), GLASS[i % 5], cos(a)*1.75, cy+sin(a)*1.75, -13.6, .34,.34,.1)
        put(lit, ball(), GLASS[(i+2) % 5], cos(a)*.9, cy+sin(a)*.9, -13.6, .18,.18,.1)
        put(s, tube([(0,cy,-13.5), (cos(a+pi/16)*2.2, cy+sin(a+pi/16)*2.2, -13.5)], .06), TRIM, 0,0,0)
    put(s, tube([(cos(i/40*2*pi)*2.35, cy+sin(i/40*2*pi)*2.35, -13.4) for i in range(41)], .22), TRIM, 0,0,0)
    # screen frame
    for y in (1.15, 10.45): put(s, box(16.4,.5,.6), BRASS, 0,y,-12.5)
    for x in (-8, 8): put(s, box(.5,9.4,.6), BRASS, x,5.8,-12.5)
    # candle stands
    for x in (-13.5, 13.5):
        for z in (-6, -1, 4, 9):
            put(s, cyl(.08,.3,3), BRASS, x,1.5,z)
            for d in (-.4, 0, .4):
                put(s, cyl(.07,.07,.7), TRIM, x+d,3.3,z); put(lit, ball(), CANDLE, x+d,3.85,z, .09,.2,.09)
    s.flattenStrong(); floor.flattenStrong()
    cm = CardMaker('screen'); cm.setFrame(-7.75, 7.75, 1.4, 10.2)
    screen = lit.attachNewNode(cm.generate()); screen.setZ(0)
    screen.setP(-90); screen.setPos(0, 0, -12.6); screen.setTwoSided(True); screen.setColor(.04,.04,.08,1)
    return screen

def bells(root):
    """A hanging bell on each side; returns the pivots so they can swing."""
    out = []
    for side in (-1, 1):
        x, z = side*11.6, 5.5
        f = root.attachNewNode('belfry')
        for d in (-1.9, 1.9):
            put(f, box(.45,7.6,.45), WOOD, x+d,3.8,z); put(f, box(.9,.4,1.6), WOOD, x+d,.2,z)
        put(f, box(4.8,.6,.7), WOOD, x,7.6,z)
        put(f, tube([(x-1.9,7.8,z), (x,9.6,z), (x+1.9,7.8,z)], .18), BRASS, 0,0,0)
        f.flattenStrong()
        pivot = root.attachNewNode('pivot'); pivot.setPos(x, 7.3, z)
        bell = lathe([(1.5,-3.6),(1.35,-3.35),(1.05,-2.9),(.85,-2.1),(.75,-1.3),(.55,-.95),(0,-.85)], 28)
        put(pivot, bell, BRASS, 0,0,0)
        put(pivot, cyl(.12,.12,.9), WOOD, 0,-.45,0); put(pivot, ball(), WOOD, 0,-3.5,0, .25,.3,.25)
        out.append(pivot)
    return out
