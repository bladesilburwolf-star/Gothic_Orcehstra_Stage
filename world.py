"""Arrow-key travel: cathedral stage -> hall of doors -> demo rooms."""
from direct.gui.DirectGui import DirectFrame, DirectButton, OnscreenText
from composer import Composer
from scoreroom import ScoreRoom
from practice import Practice
from shapes import cyl, ball, box, tube
from stage import put, yaw
from scene import STONE, SHADE, TRIM, WOOD, BRASS, CANDLE, arch
from quality import texture

HX = 200                                  # where the right hall is built
DOORS = ['Score Writing Room', 'Piano Practice Room', 'Locked', 'Locked']
def door_x(i): return -12 + i*8

class World:
    def __init__(self, app):
        self.app, self.mode, self.door, self.busy = app, 'stage', 0, None
        self.x, self.target, self.fade, self.time = 5.0, 5.0, 0.0, 0.0
        self.hinges = []; self.build()
        self.composer = Composer(app.root); self.composer.node.setScale(1.25)
        self.room = ScoreRoom(app, self.leave_room)
        self.piano = Practice(app, self.leave_room)
        self.black = DirectFrame(parent=app.render2d, frameColor=(0,0,0,1), frameSize=(-1,1,-1,1), sortOrder=50); self.black.hide()
        self.arrows = [DirectButton(text=t, scale=.11, pos=(x,0,.08), parent=a, command=self.arrow, extraArgs=[d], frameColor=(.24,.15,.07,.9), text_fg=(1,.92,.7,1), pad=(.5,.25))
                       for t, x, a, d in (('<', .16, app.a2dLeftCenter, -1), ('>', -.16, app.a2dRightCenter, 1))]
        self.label = OnscreenText('', parent=app.a2dTopCenter, pos=(0,-.16), scale=.065, fg=(1,.88,.6,1), shadow=(0,0,0,1), mayChange=True)
        app.accept('arrow_left', self.arrow, [-1]); app.accept('arrow_right', self.arrow, [1])
        app.accept('arrow_up', self.enter); app.accept('enter', self.enter)

    def build(self):
        root = self.app.root; s = root.attachNewNode('hall'); doors = root.attachNewNode('halldoors')
        s.setX(HX); doors.setX(HX); glow = self.app.lit.attachNewNode('halllights'); glow.setX(HX)
        floor = s.attachNewNode('tiles')
        for i in range(-10, 11):
            for j in range(-1, 4): put(floor, box(2,.5,2), TRIM if (i+j) % 2 else SHADE, i*2, -.26, j*2)
        walls = s.attachNewNode('walls'); put(walls, box(42,12,.6), SHADE, 0,6,-2.4)
        for i, name in enumerate(DOORS):
            x = door_x(i)
            pts = [(px+x, py, pz) for px, py, pz in arch(1.9, 4.6, -1.8, .7)]
            put(walls, tube(pts, .32), STONE, 0,0,0)
            put(walls, box(3.6,6,.1), (.02,.015,.03,1), x,3,-2.05)
            hinge = doors.attachNewNode('hinge'); hinge.setPos(x-1.7, 0, -1.7); self.hinges.append(hinge)
            put(hinge, box(3.4,5.8,.18), WOOD, 1.7,2.9,0)
            for y in (1.2, 4.4): put(hinge, box(3.2,.18,.06), BRASS, 1.7,y,.12)
            put(hinge, ball(), BRASS, 2.9,2.8,.22, .17,.17,.17)
            for dx in (-2.9, 2.9):
                put(walls, cyl(.08,.08,.8), BRASS, x+dx,4.2,-1.8); put(glow, ball(), CANDLE, x+dx,4.85,-1.8, .14,.28,.14)
        walls.setShaderInput('detail', texture('stone')); floor.setShaderInput('detail', texture('marble'))
        doors.setShaderInput('detail', texture('wood')); floor.flattenStrong(); walls.flattenStrong()

    def show_stage_ui(self, on):
        for w in (self.app.panel, self.app.status): w.show() if on else w.hide()

    def arrow(self, d):
        if self.busy or self.mode in ('room', 'piano') or self.app.audio_browser.frame or self.app.video_browser.frame: return
        if self.mode == 'stage':
            if d < 0: self.message = 'The left hall is still sealed.'; self.label['text'] = self.message; return
            self.app.stop(); self.target, self.busy = 17, 'to_hall'
        else:
            if self.door + d < 0: self.target, self.busy = -18, 'to_stage'
            else: self.door = min(len(DOORS)-1, self.door+d); self.target = door_x(self.door)

    def enter(self):
        if self.mode != 'hall' or self.busy or abs(self.x-self.target) > .1: return
        if DOORS[self.door] == 'Locked': self.label['text'] = 'This door is locked for now.'
        else: self.busy = 'opening'

    def switch(self):
        """Called while the screen is black."""
        if self.busy == 'to_hall':
            self.mode, self.door, self.x, self.target = 'hall', 0, -18.0, door_x(0); self.show_stage_ui(False)
        elif self.busy == 'to_stage':
            self.mode, self.x, self.target = 'stage', 17.0, 5.0; self.show_stage_ui(True); self.label['text'] = ''
        else:
            self.mode = ('room', 'piano')[self.door]; (self.room, self.piano)[self.door].show(); self.label['text'] = ''
            for a in self.arrows: a.hide()
        pos, look = self.app.aim(); self.app.camera.setPos(pos); self.app.look = look

    def leave_room(self):
        (self.room if self.mode == 'room' else self.piano).hide(); self.mode = 'hall'
        for a in self.arrows: a.show()

    def update(self, dt):
        walking = abs(self.target-self.x) > .05
        if walking: self.x += max(-9*dt, min(9*dt, self.target-self.x))
        heading = yaw((1 if self.target > self.x else -1)*1.5708 if walking else 0)
        if self.busy in ('to_hall', 'to_stage', 'opening') and not walking:
            self.fade += dt*3
            if self.fade >= 1: self.switch(); self.busy = 'reveal'
        elif self.fade > 0:
            self.fade = max(0, self.fade-dt*3)
            if not self.fade: self.busy = None
        if self.fade > 0: self.black.show(); self.black.setAlphaScale(min(1, self.fade))
        else: self.black.hide()
        if self.mode == 'hall':
            self.composer.node.setPos(HX+self.x, 0, 1.5)
            if not walking and not self.busy and self.label['text'] != 'This door is locked for now.':
                self.label['text'] = DOORS[self.door] + ('' if DOORS[self.door] == 'Locked' else '  -  Up or Enter to open')
            if walking: self.label['text'] = ''
        else: self.composer.node.setPos(self.x, 0, 12.2)
        self.composer.animate(dt, walking, heading)
