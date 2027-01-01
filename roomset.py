"""The furnished writing room: furniture, record player, lights and the score shelf."""
from math import sin, cos, pi
from shapes import lathe, cyl, ball, box, tube
from stage import put, yaw
from quality import texture

RX = -200
WOOD, DARKWOOD, BRASS = (.46,.25,.11,1), (.25,.13,.07,1), (.72,.53,.22,1)
WALL, PAPER, RED, BLACK = (.26,.16,.2,1), (.93,.86,.68,1), (.5,.08,.1,1), (.05,.05,.06,1)
LIT, UNLIT = (1,.8,.42,1), (.2,.16,.12,1)
# clickable spots (x, y, z)
SPOTS = {'lamp':(-2.2,4.2,0), 'floor':(-9.3,6,-3.5), 'chandelier':(0,8.3,-1), 'record':(-6.2,3.3,-2)}

class RoomSet:
    def __init__(self, app, at=RX, practice=False):
        s = app.root.attachNewNode('room'); s.setX(at); self.node = s; self.practice = practice
        glow = app.lit.attachNewNode('roomglow'); glow.setX(at); self.glow = glow
        if practice: s.setScale(1.35); glow.setScale(1.35)
        wood = s.attachNewNode('woodwork'); walls = s.attachNewNode('plaster'); metal = s.attachNewNode('fittings'); rest = s.attachNewNode('furnishings')
        for i in range(-12, 12): put(wood, box(.96,.4,13), DARKWOOD if i % 3 else WOOD, i+.5,-.2,.5)
        put(walls, box(25,11,.4), WALL, 0,5.5,-6); put(walls, box(.4,11,13), WALL, -12,5.5,.5); put(walls, box(.4,11,13), WALL, 12,5.5,.5)
        put(wood, box(25,.5,.6), WOOD, 0,3,-5.8); put(rest, box(11,.06,6), RED, 0,.04,.5); put(rest, box(9.6,.07,4.8), (.62,.43,.2,1), 0,.05,.5); put(rest, box(9,.08,4.2), RED, 0,.06,.5)
        if not practice:
            # desk, chair, paper, inkwell and quill
            put(wood, box(6,.3,2.8), WOOD, 0,2.5,0)
            for x in (-2.7, 2.7):
                for z in (-1.1, 1.1): put(wood, box(.3,2.4,.3), DARKWOOD, x,1.2,z)
            put(wood, box(2,.7,2.5), DARKWOOD, 1.9,2,0); put(metal, ball(), BRASS, 1.9,2,1.3, .14,.14,.14)
            put(wood, box(1.5,.2,1.4), WOOD, 0,1.5,2.2); put(wood, box(1.5,1.9,.2), WOOD, 0,2.5,2.9)
            for x in (-.6, .6): put(wood, box(.15,1.5,.15), DARKWOOD, x,.75,1.7); put(wood, box(.15,1.5,.15), DARKWOOD, x,.75,2.8)
            put(rest, box(1.7,.04,1.2), PAPER, 0,2.68,.2, ry=.1); put(rest, cyl(.17,.22,.3), BLACK, 1.5,2.8,.5); put(rest, ball(), PAPER, 1.7,3.35,.5, .08,.55,.03, rz=-.35)
        if practice: self.dress(walls, wood, metal, glow)
        # desk lamp, floor lamp, chandelier
        put(metal, cyl(.35,.45,.15), BRASS, -2.2,2.72,0); put(metal, cyl(.06,.06,1.4), BRASS, -2.2,3.4,0)
        put(metal, cyl(.07,.07,6), BRASS, -9.3,3,-3.5); put(metal, cyl(.5,.7,.15), BRASS, -9.3,.1,-3.5)
        put(metal, cyl(.04,.04,2.4), BRASS, 0,9.6,-1); put(metal, tube([(cos(i/24*2*pi)*1.5, 8.3, -1+sin(i/24*2*pi)*1.5) for i in range(25)], .09), BRASS, 0,0,0)
        self.shades = {'lamp': [put(glow, lathe([(.75,0),(.3,.6),(0,.62)]), LIT, -2.2,3.9,0)],
                       'floor': [put(glow, lathe([(1.1,0),(.55,1.2),(0,1.22)]), LIT, -9.3,5.6,-3.5)],
                       'chandelier': [put(glow, ball(), LIT, cos(i*pi/3)*1.5, 8.65, -1+sin(i*pi/3)*1.5, .13,.28,.13) for i in range(6)]}
        # record player on its own table
        put(wood, box(2.8,.2,2.2), DARKWOOD, -6.2,2,-2)
        for x in (-7.4, -5):
            for z in (-2.9, -1.1): put(wood, box(.18,2,.18), DARKWOOD, x,1,z)
        put(wood, box(2.3,.6,1.8), WOOD, -6.2,2.4,-2)
        self.disc = rest.attachNewNode('disc'); self.disc.setPos(-6.35,2.78,-2)
        put(self.disc, cyl(.75,.75,.08,28), BLACK, 0,0,0); put(self.disc, cyl(.26,.26,.1,20), RED, 0,.01,0); put(self.disc, box(.4,.02,.06), PAPER, 0,.07,0)
        put(metal, tube([(-5.25,2.85,-2.6),(-5.3,3.1,-2.4),(-5.9,2.9,-1.9)], .05), BRASS, 0,0,0)
        put(metal, tube([(-7,2.7,-2.6),(-7.3,3.6,-2.8),(-7,4.3,-2.6)], .14), BRASS, 0,0,0)
        put(metal, lathe([(.14,0),(.3,.5),(.65,1),(1.25,1.35)], 24), BRASS, -7,4.3,-2.6, rx=.9, rz=-.5)
        # window, picture, globe
        put(wood, box(5,4.4,.2), DARKWOOD, -1.5,6.4,-5.75)
        for i in range(3):
            for j in range(3): put(glow, box(1.3,1.15,.05), (.12,.2,.42,1), -3+i*1.5, 5.1+j*1.3, -5.6)
        put(metal, box(2.6,3,.15), BRASS, -8.5,7,-5.7); put(rest, box(2.2,2.6,.1), (.12,.22,.18,1), -8.5,7,-5.6)
        put(metal, cyl(.08,.4,1.6), BRASS, 9.5,.8,1.5); put(rest, ball(16), (.2,.4,.5,1), 9.5,2.3,1.5, .8,.8,.8)
        # the score shelf
        put(wood, box(7.4,8.6,.2), DARKWOOD, 7,4.5,-5.7)
        for x in (3.3, 10.7): put(wood, box(.3,8.6,1.4), WOOD, x,4.5,-5.1)
        for y in (.4, 2.4, 4.4, 6.4, 8.6): put(wood, box(7.6,.2,1.4), WOOD, 7,y,-5.1)
        walls.setShaderInput('detail', texture('grain')); wood.setShaderInput('detail', texture('wood')); metal.setShaderInput('detail', texture('metal'))
        for n in (wood, walls, metal): n.flattenStrong()
        self.shelf = s.attachNewNode('shelved')
        self.on = dict(lamp=True, floor=True, chandelier=True); self.app = app
        if practice:
            for m in self.shades['lamp']: m.hide()
        else: self.light()

    def dress(self, walls, wood, metal, glow):
        """Extra finery for the practice room."""
        velvet = (.5,.05,.09,1)
        for side in (-1, 1):
            for i in range(5): put(walls, cyl(.28,.34,6), velvet, -1.5+side*(2.8+i*.4), 6, -5.4)
            put(metal, box(.5,.2,.7), BRASS, -1.5+side*3.6, 5, -5.3)
        put(metal, box(9,.15,.2), BRASS, -1.5,9.1,-5.4)
        for x in (-11.6, 11.6):
            for z in (-3, 2):
                put(metal, box(.3,.9,.3), BRASS, x,5.6,z)
                self.flames = getattr(self, 'flames', []) + [put(glow, ball(), LIT, x*.98,6.3,z, .16,.32,.16)]

    def tint(self, color, bright):
        shade = tuple(min(1, c*.65)*min(1, .35+bright*.65) for c in color) + (1,)
        for m in self.shades['floor'] + self.shades['chandelier'] + self.flames: m.setColor(shade)

    def toggle(self, name): self.on[name] = not self.on[name]; self.light()
    def light(self):
        for name, shades in self.shades.items():
            for m in shades: m.setColor(LIT if self.on[name] else UNLIT)
        self.app.root.setShaderInput('roomLamps', tuple(float(self.on[k]) for k in ('lamp','floor','chandelier')))

    def fill_shelf(self, count):
        """One scroll per finished score; every ten are bound into a book. Returns clickable spots."""
        self.shelf.getChildren().detach(); spots = {}
        books, loose = divmod(count, 10)
        for b in range(min(books, 30)):
            x, y = 3.9 + (b % 10)*.68, 5.55 - 2*(b // 10)
            color = [(.55,.08,.1,1), (.08,.25,.45,1), (.08,.36,.2,1), (.4,.12,.42,1)][b % 4]
            put(self.shelf, box(.52,1.9,1), color, x,y,-5)
            for d in (-.6, .6): put(self.shelf, box(.54,.1,1.02), BRASS, x,y+d,-5)
            spots['book', b] = (x,y,-4.5)
        for i in range(loose):
            x, y = 4.1 + (i % 5)*1.4, 7.75 - .85*(i // 5)
            put(self.shelf, cyl(.3,.3,1.1), PAPER, x,y-.5,-4.9, rx=pi/2); put(self.shelf, cyl(.32,.32,.2), RED, x,y-.5,-4.9, rx=pi/2)
            spots['score', books*10+i] = (x,y-.5,-4.4)
        return spots
