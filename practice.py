"""Piano Practice Room: pick a saved score and play along with it."""
import json, os, wave
from math import sin
import numpy as np
import pygame
from panda3d.core import LineSegs, Point3
from direct.gui.DirectGui import DirectFrame, DirectButton, DirectSlider, OnscreenText
import audio
from instruments import LIST, sound
from roomset import RoomSet
from scoreroom import FOLDER, PITCHES, NAMES, TEMPOS, STEPS, PAPER, INK
from composer import Composer
from shapes import cyl, ball, box
from stage import put, yaw

PX, SIZE = -400, 1.35
KEYS = ['q','w','e','r','t','y','u','i','o','p','[',']','\\']
IVORY, TARGET, PRESSED, BLACK = (.4,.39,.36,1), (1,.78,.15,1), (.35,.75,.45,1), (.04,.04,.05,1)
LIGHTS = [('Candlelight',(1.6,1.0,.5)), ('Moonlight',(.5,.75,1.7)), ('Concert white',(1.5,1.45,1.35)), ('Crimson',(1.8,.35,.35)), ('Emerald',(.4,1.5,.8))]
LEFT, WIDTH, BOTTOM, GAP, LEAD = -.95, 1.95, .38, .037, 2.0

class Practice:
    def __init__(self, app, on_leave):
        self.app, self.number, self.light, self.bright = app, None, 0, .8
        self.targets, self.clock, self.hits, self.done, self.backing, self.flash = [], None, 0, set(), True, {}
        self.build_room(); self.build_ui(on_leave)
        pygame.mixer.set_num_channels(32)
        self.tones = [pygame.sndarray.make_sound(np.repeat((sound(0, p, .35)*16000).astype(np.int16)[:, None], 2, 1)) for p in PITCHES]
        for i, k in enumerate(KEYS):
            if k != 'p': app.accept(k, self.press, [i])
        app.accept('p', lambda: self.press(9) if app.world.mode == 'piano' else app.quality.toggle_menu())
        self.set_light(0); self.hide()

    # ---------- 3D ----------
    def build_room(self):
        self.set = RoomSet(self.app, PX, practice=True); s = self.set.node
        p = s.attachNewNode('grand'); p.setZ(.6)
        put(p, box(9.4,.8,1.9), BLACK, 0,2.1,1.4); put(p, box(9,1,2.6), BLACK, 0,2.3,-.7); put(p, cyl(3,3,1,40), BLACK, -1.2,2.3,-2)
        put(p, cyl(2.7,2.7,.1,40), BLACK, -1.4,3.15,-2.2, rx=.18); put(p, cyl(.06,.06,.6), (.72,.53,.22,1), .9,3,-1.2)
        for x, z in ((-4.2,1.6), (4.2,1.6), (-2,-3.6)): put(p, cyl(.28,.18,2.2), BLACK, x,.7,z)
        put(p, box(3.4,.35,1.3), (.4,.06,.08,1), 0,1.2,4.2)
        for x in (-1.4,1.4): put(p, box(.25,1.1,1), BLACK, x,.55,4.2)
        self.keys = [put(p, box(.62,.22,1.6), IVORY, (i-6)*.67, 2.62, 1.75) for i in range(13)]
        for i, n in enumerate(NAMES[:-1]):
            if n not in 'EB': put(p, box(.38,.3,1), BLACK, (i-5.5)*.67, 2.86, 1.4)
        self.who = Composer(s); self.who.node.setScale(1.25); self.who.node.setPos(5.6, 0, 1.5); self.who.node.setQuat(yaw(-.7))

    # ---------- screen ----------
    def build_ui(self, on_leave):
        self.root = self.app.aspect2d.attachNewNode('practiceui')
        def button(text, x, z, cmd, args=(), parent=None, scale=.052):
            return DirectButton(parent=parent or self.root, text=text, scale=scale, pos=(x,0,z), command=cmd, extraArgs=list(args),
                                frameColor=(.3,.18,.08,1), text_fg=(1,.92,.7,1), pad=(.35,.22))
        self.button = button
        self.page = DirectFrame(parent=self.root, frameColor=PAPER, frameSize=(-1.12,1.08,.28,.97))
        self.title = OnscreenText('', parent=self.page, pos=(0,.89), scale=.052, fg=INK, mayChange=True)
        lines = LineSegs(); lines.setThickness(2); lines.setColor(*INK)
        for row in (2,4,6,8,10): lines.moveTo(LEFT,0,BOTTOM+row*GAP); lines.drawTo(LEFT+WIDTH,0,BOTTOM+row*GAP)
        self.page.attachNewNode(lines.create())
        self.marks = self.page.attachNewNode('marks')
        self.cursor = DirectFrame(parent=self.page, frameColor=(.8,.4,.05,.5), frameSize=(0,.012,BOTTOM-.03,BOTTOM+12*GAP+.03)); self.cursor.hide()
        button('Choose score', -1.4, .88, self.open_menu); button('Start', -1.4, .74, self.start); button('Stop', -1.4, .6, self.stop)
        self.back_btn = button('Backing: on', -1.4, .46, self.flip_backing)
        self.light_btn = button('Light: Concert white', 1.37, .88, lambda: self.set_light((self.light+1) % len(LIGHTS)))
        OnscreenText('Brightness', parent=self.root, pos=(1.37,.76), scale=.045, fg=(1,.92,.7,1))
        self.slider = DirectSlider(parent=self.root, range=(0,1.6), value=self.bright, pos=(1.37,0,.68), scale=.22)
        self.slider['command'] = self.dim
        button('Back to hall', 1.37, .52, lambda: (self.stop(), on_leave()))
        for i, k in enumerate(KEYS): button(f'{NAMES[i]}\n{k.upper()}', (i-6)*.2, -.85, self.press, (i,), scale=.06)
        self.info = OnscreenText('', parent=self.root, pos=(0,.21), scale=.048, fg=(1,.92,.7,1), shadow=(0,0,0,1), mayChange=True)
        self.menu = None

    def show(self): self.root.show(); self.select(self.number); self.info['text'] = 'Play the keys with Q to \\ or click them.'
    def hide(self):
        self.root.hide(); self.close_menu()
    def aim(self): return Point3(PX,-27,15), Point3(PX,0,3.4), .04

    def set_light(self, i):
        self.light = i; self.light_btn['text'] = 'Light: ' + LIGHTS[i][0]; self.dim()
    def dim(self):
        if hasattr(self, 'slider'): self.bright = self.slider['value']
        self.app.root.setShaderInput('pianoLight', tuple(c*self.bright for c in LIGHTS[self.light][1]))
        self.set.tint(LIGHTS[self.light][1], self.bright)

    # ---------- score menu ----------
    def saved(self):
        n = 0
        while os.path.exists(os.path.join(FOLDER, f'score{n+1}.wav')): n += 1
        return n
    def close_menu(self):
        if self.menu: self.menu.destroy(); self.menu = None
    def open_menu(self, first=0):
        self.close_menu(); self.stop(); total = self.saved()
        self.menu = DirectFrame(parent=self.root, frameColor=(.13,.08,.05,.98), frameSize=(-.55,.55,-.65,.75), state='normal')
        OnscreenText('Saved scores', parent=self.menu, pos=(0,.64), scale=.065, fg=(1,.85,.5,1))
        self.button('Free play', 0, .5, self.select, (None,), self.menu)
        for i in range(first, min(total, first+10)):
            j = i-first; self.button(f'Score {i+1}', -.22 if j % 2 == 0 else .22, .34-(j//2)*.14, self.select, (i+1,), self.menu)
        if first: self.button('Previous', -.3, -.42, self.open_menu, (first-10,), self.menu)
        if first+10 < total: self.button('Next', .3, -.42, self.open_menu, (first+10,), self.menu)
        if not total: OnscreenText('Finish a score in the\nwriting room first.', parent=self.menu, pos=(0,.2), scale=.052, fg=(1,1,1,1))
        self.button('Close', 0, -.57, self.close_menu, (), self.menu)

    def select(self, number):
        self.close_menu(); self.stop(); self.number, self.targets = number, []
        self.marks.getChildren().detach()
        self.title['text'] = f'Score {number}' if number else 'Free play'
        if not number: return
        try:
            with open(os.path.join(FOLDER, f'score{number}.json')) as f: data = json.load(f)
        except (OSError, ValueError):
            self.title['text'] += '  (older save: music only, no written notes)'; return
        self.step_time = 30 / TEMPOS[data['tempo']]
        pitched = sorted({(step, row) for step, row, voice in data['notes'] if isinstance(LIST[voice][1], int)})
        for step, row in pitched:
            mark = DirectFrame(parent=self.marks, frameColor=INK, frameSize=(-.016,.016,-.015,.015), pos=(LEFT+(step+.5)*WIDTH/STEPS,0,BOTTOM+row*GAP))
            self.targets.append((step*self.step_time, row, mark))

    # ---------- playing ----------
    def flip_backing(self): self.backing = not self.backing; self.back_btn['text'] = 'Backing: on' if self.backing else 'Backing: off'; self.stop()
    def start(self):
        if not self.number: self.info['text'] = 'Choose a score first.'; return
        self.stop()
        try:
            with wave.open(os.path.join(FOLDER, f'score{self.number}.wav'), 'rb') as w:
                data = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2)
        except (OSError, ValueError, wave.Error) as e: self.info['text'] = f'Could not open it: {e}'; return
        self.track = pygame.sndarray.make_sound(np.ascontiguousarray(data)); self.length = len(data)/audio.RATE
        self.clock, self.started, self.hits, self.done = -LEAD, False, 0, set()
        for _, _, mark in self.targets: mark['frameColor'] = INK
        self.info['text'] = 'Get ready...'

    def stop(self):
        if self.clock is not None: pygame.mixer.stop()
        self.clock = None; self.cursor.hide()

    def press(self, i):
        if self.app.world.mode != 'piano': return
        self.tones[i].play(); self.flash[i] = .18
        if self.clock is None: return
        near = [(abs(t-self.clock), n) for n, (t, row, _) in enumerate(self.targets) if row == i and n not in self.done and abs(t-self.clock) < .3]
        if near:
            n = min(near)[1]; self.done.add(n); self.hits += 1; self.targets[n][2]['frameColor'] = PRESSED

    def update(self, dt):
        if self.app.world.mode != 'piano': return
        self.who.animate(dt, False, yaw(-.7))
        upcoming = set()
        if self.clock is not None:
            self.clock += dt
            if self.clock >= 0:
                if not self.started:
                    self.started = True
                    if self.backing: self.track.play()
                self.cursor.show(); self.cursor.setX(LEFT + min(1, self.clock/(STEPS*self.step_time if self.targets else self.length))*WIDTH)
                if self.targets: self.info['text'] = f'Notes hit: {self.hits} of {len(self.targets)}'
            upcoming = {row for t, row, _ in self.targets if -.1 < t-self.clock < .35}
            if self.clock > self.length:
                result = f'Finished: {self.hits} of {len(self.targets)} notes.' if self.targets else 'Finished.'
                self.stop(); self.info['text'] = result
        for i, key in enumerate(self.keys):
            self.flash[i] = max(0, self.flash.get(i, 0)-dt)
            key.setColor(PRESSED if self.flash[i] else TARGET if i in upcoming else IVORY)
            key.setY(2.52 if self.flash[i] else 2.62)
