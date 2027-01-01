"""Demo: write a short score, hear it, and save it for the stage."""
import os, wave, json
import numpy as np
from math import pi
import pygame
from panda3d.core import LineSegs, TextNode
from direct.gui.DirectGui import DirectFrame, DirectButton, OnscreenText
import audio
from panda3d.core import Point2, Point3
from instruments import LIST, sound
from roomset import RoomSet, SPOTS, RX
from composer import Composer
from stage import yaw

STEPS = 32
PITCHES = [60,62,64,65,67,69,71,72,74,76,77,79,81]          # C4 to A5
NAMES = ['C','D','E','F','G','A','B','C','D','E','F','G','A']
TEMPOS = [80, 110, 140]
LEFT, WIDTH, BOTTOM, GAP = -1.15, 2.4, -.38, .065
INK, PAPER, GOLD = (.12,.07,.04,1), (.93,.86,.68,1), (.62,.45,.19,1)
FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scores')

class ScoreRoom:
    def __init__(self, app, on_leave):
        self.app, self.notes, self.voice, self.tempo, self.began = app, {}, 0, 1, None
        self.set = RoomSet(app); self.spots, self.spin, self.channel = {}, 0, None
        self.who = Composer(self.set.node); self.who.node.setScale(1.25); self.who.node.setPos(3.6, 0, .6); self.who.node.setQuat(yaw(-.6))
        self.root = app.aspect2d.attachNewNode('scoreui')
        self.page = self.root.attachNewNode('page'); self.page.setScale(.68); self.page.setPos(.2, 0, -.47)
        self.sheet = DirectFrame(parent=self.page, frameColor=PAPER, frameSize=(-1.45,1.35,-.55,.62), state='normal')
        lines = LineSegs(); lines.setThickness(2); lines.setColor(*INK)
        for row in (2,4,6,8,10):
            lines.moveTo(LEFT,0,BOTTOM+row*GAP); lines.drawTo(LEFT+WIDTH,0,BOTTOM+row*GAP)
        for bar in range(0, STEPS+1, 8):
            x = LEFT + bar*WIDTH/STEPS; lines.moveTo(x,0,BOTTOM+2*GAP); lines.drawTo(x,0,BOTTOM+10*GAP)
        self.sheet.attachNewNode(lines.create())
        for i, n in enumerate(NAMES): OnscreenText(n, parent=self.sheet, pos=(LEFT-.1, BOTTOM+i*GAP-.012), scale=.045, fg=INK)
        self.cursor = DirectFrame(parent=self.sheet, frameColor=(.8,.5,.1,.35), frameSize=(0,WIDTH/STEPS,BOTTOM-.04,BOTTOM+12*GAP+.04)); self.cursor.hide()
        self.sheet.bind('press-mouse1-', self.click)
        def button(text, x, z, cmd, parent, scale=.065, color=(.3,.18,.08,1)):
            return DirectButton(parent=parent, text=text, scale=scale, pos=(x,0,z), command=cmd, frameColor=color, text_fg=(1,.92,.7,1), pad=(.35,.22))
        self.picks = []
        for i, (name, _, _, color) in enumerate(LIST):
            self.picks.append(button(name, -2.17 + (i // 11)*.47, .55 - (i % 11)*.115, self.pick, self.page, .054, color))
            self.picks[i]['extraArgs'] = [i]
        for text, x, cmd in (('Play',-1.25,self.play), ('Stop',-.98,self.stop), ('Clear',-.68,self.clear), ('Complete score',.38,self.complete)):
            button(text, x, -.68, cmd, self.page)
        self.tempo_btn = button('Tempo: 110', -.22, -.68, self.next_tempo, self.page)
        self.page_btn = button('Hide page', 1.0, -.68, self.flip_page, self.page)
        self.show_btn = button('Show page', -.25, -.9, self.flip_page, self.root, .05)
        button('Back to hall', 1.42, .9, lambda: (self.stop(), on_leave()), self.root, .05)
        self.info = OnscreenText('', parent=self.root, pos=(0,.9), scale=.046, fg=(1,.92,.7,1), shadow=(0,0,0,1), mayChange=True)
        app.accept('mouse1', self.click_room)
        self.pick(0); self.hide()

    def show(self):
        self.root.show(); self.page.show(); self.show_btn.hide(); self.page_btn.show(); self.refresh()
        self.info['text'] = 'Click lamps, the record player or the shelf. Click the page to write.'
    def hide(self): self.root.hide()
    def flip_page(self):
        if self.page.isHidden(): self.page.show(); self.show_btn.hide()
        else: self.page.hide(); self.show_btn.show()

    def aim(self):
        if self.page.isHidden(): return Point3(RX,-23,8.5), Point3(RX,2,4.2), 0
        return Point3(RX,-26,9), Point3(RX,2,4.2), -.23

    def pick(self, i):
        self.voice = i
        for k, b in enumerate(self.picks): b.setScale(.063 if k == i else .054)
        self.info['text'] = f'Writing for {LIST[i][0]}.' if hasattr(self, 'info') else ''

    def click(self, event=None):
        m = self.app.mouseWatcherNode.getMouse()
        p = self.sheet.getRelativePoint(self.app.render2d, (m.x, 0, m.y))
        step, row = int((p.x-LEFT)//(WIDTH/STEPS)), round((p.z-BOTTOM)/GAP)
        if 0 <= step < STEPS and 0 <= row < len(PITCHES): self.toggle(step, row)

    def toggle(self, step, row):
        """Each square holds one note per instrument."""
        self.stop(); key = (step, row, self.voice)
        if key in self.notes: self.notes.pop(key).removeNode(); return
        ink = LIST[self.voice][3]
        mark = self.sheet.attachNewNode('note'); mark.setPos(LEFT+(step+.5)*WIDTH/STEPS, 0, BOTTOM+row*GAP)
        DirectFrame(parent=mark, frameColor=ink, frameSize=(-.027,.027,-.024,.024))
        DirectFrame(parent=mark, frameColor=ink, frameSize=(.019,.027,0,.19))
        if row in (0, 12): DirectFrame(parent=mark, frameColor=ink, frameSize=(-.045,.045,-.004,.004))
        self.notes[key] = mark

    def next_tempo(self): self.stop(); self.tempo = (self.tempo+1) % 3; self.tempo_btn['text'] = f'Tempo: {TEMPOS[self.tempo]}'
    def clear(self):
        self.stop()
        for mark in self.notes.values(): mark.removeNode()
        self.notes = {}
    def step_time(self): return 30 / TEMPOS[self.tempo]

    def render(self):
        d = self.step_time(); out = np.zeros(int((STEPS*d+1.5)*audio.RATE), np.float32)
        for step, row, voice in self.notes:
            w = sound(voice, PITCHES[row], d); i = int(step*d*audio.RATE); out[i:i+w.size] += w[:out.size-i]
        out = (out / max(1, np.abs(out).max()) * 28000).astype(np.int16)
        return np.repeat(out[:, None], 2, 1)

    def start(self, data):
        pygame.mixer.stop(); self.sound = pygame.sndarray.make_sound(data); self.channel = self.sound.play()
    def play(self):
        if not self.notes: self.info['text'] = 'Write a few notes first.'; return
        self.stop(); self.start(self.render()); self.began = 0.0; self.cursor.show()
    def stop(self):
        pygame.mixer.stop(); self.began = self.channel = None; self.cursor.hide()

    def path(self, i): return os.path.join(FOLDER, f'score{i+1}.wav')
    def count(self):
        n = 0
        while os.path.exists(self.path(n)): n += 1
        return n
    def refresh(self): self.spots = self.set.fill_shelf(self.count())

    def complete(self):
        if len(self.notes) < 4: self.info['text'] = 'A finished score needs at least four notes.'; return
        try:
            os.makedirs(FOLDER, exist_ok=True); n = self.count()
            with wave.open(self.path(n), 'wb') as w:
                w.setnchannels(2); w.setsampwidth(2); w.setframerate(audio.RATE); w.writeframes(self.render().tobytes())
            with open(self.path(n)[:-4] + '.json', 'w') as f: json.dump(dict(tempo=self.tempo, notes=list(self.notes)), f)
        except OSError as e: self.info['text'] = f'Could not save: {e}'; return
        self.clear(); self.refresh()
        self.info['text'] = f'Ten scores! Volume {(n+1)//10} appears on the shelf.' if (n+1) % 10 == 0 else f'Score {n+1} is on the shelf. {10-(n+1) % 10} more for a book.'

    def records(self, numbers, label):
        """Play finished scores on the record player."""
        try:
            data = []
            for i in numbers:
                with wave.open(self.path(i), 'rb') as w: data.append(np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2))
            self.stop(); self.start(np.ascontiguousarray(np.concatenate(data))); self.info['text'] = 'Now playing ' + label
        except (OSError, ValueError, wave.Error) as e: self.info['text'] = f'Could not play: {e}'

    def click_room(self):
        app = self.app
        if app.world.mode != 'room' or not app.mouseWatcherNode.hasMouse() or app.mouseWatcherNode.isOverRegion(): return
        m, best, found = app.mouseWatcherNode.getMouse(), .11, None
        for key, (x, y, z) in list(SPOTS.items()) + list(self.spots.items()):
            p = Point2()
            if app.camLens.project(app.camera.getRelativePoint(app.render, Point3(RX+x, -z, y)), p) and (p-m).length() < best: best, found = (p-m).length(), key
        if found: self.use(found)

    def use(self, key):
        if key in self.set.on: self.set.toggle(key)
        elif key == 'record':
            if self.channel and self.channel.get_busy(): self.stop(); self.info['text'] = 'Record stopped.'
            elif self.count(): self.records([self.count()-1], f'score {self.count()}.')
            else: self.info['text'] = 'Complete a score to have something to play.'
        elif key[0] == 'score': self.records([key[1]], f'score {key[1]+1}.')
        else: self.records(range(key[1]*10, key[1]*10+10), f'volume {key[1]+1}.')

    def update(self, dt):
        if self.app.world.mode != 'room': return
        self.who.animate(dt, False, yaw(-.6))
        if self.channel and self.channel.get_busy(): self.spin += dt*200; self.set.disc.setH(0); self.set.disc.setR(0); self.set.disc.setQuat(yaw(self.spin*pi/180))
        if self.began is None: return
        self.began += dt; step = int(self.began / self.step_time())
        if step >= STEPS: self.began = None; self.cursor.hide()
        else: self.cursor.setX(LEFT + step*WIDTH/STEPS)
