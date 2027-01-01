#!/usr/bin/env python3
"""Gothic Cathedral Orchestra: MP3-driven stage with a video screen and bells."""
import os, sys, time, random
from math import sin, pi
import numpy as np
from panda3d.core import loadPrcFileData, AmbientLight, DirectionalLight, TextNode, Point3, LineSegs, MovieTexture, TextureStage, Filename
loadPrcFileData('', 'window-title Cathedral Orchestra\nwin-size 1280 760\naudio-library-name null\ntextures-power-2 none')
import pygame
from direct.showbase.ShowBase import ShowBase
from direct.gui.DirectGui import DirectButton, DirectFrame, DirectSlider, DirectOptionMenu, OnscreenText
import audio, bloom, scene, stage
from quality import Quality
from world import World
from browser import Browser
from shapes import ball, box

BRASS, DARKBRASS, IVORY = (.62,.45,.19,1), (.24,.15,.07,1), (1,.92,.7,1)
TINTS = [(1,1,1,1), (.62,.72,1.15,1), (1.15,.62,.62,1)]
def V(x, y, z): return Point3(x, -z, y)

class App(ShowBase):
    def __init__(self):
        super().__init__()
        pygame.mixer.init(audio.RATE, -16, 2, 2048)
        self.disableMouse(); self.setBackgroundColor(.03,.025,.05,1)
        self.root = self.render.attachNewNode('root'); self.root.setP(90)
        self.lit = self.root.attachNewNode('lit'); self.lit.setLightOff()
        self.screen = scene.build(self.root, self.lit)
        self.bells = scene.bells(self.root)
        self.secs = stage.seating(self.root)
        amb = AmbientLight('a'); amb.setColor((.38,.36,.44,1)); sun = DirectionalLight('s'); sun.setColor((.7,.62,.52,1))
        self.render.setLight(self.render.attachNewNode(amb)); d = self.render.attachNewNode(sun); d.setHpr(20,-40,0); self.render.setLight(d)
        self.camLens.setFov(76)
        self.glow = bloom.make(self); self.strength, self.threshold, self.sense, self.volume = .7, .62, .5, .8
        self.sound = self.levels = self.channel = self.movie = None
        self.playing = self.paused = False; self.start = self.pause_at = 0
        self.notes_on = self.auto_bells = True; self.tint = 0
        self.floats, self.wait, self.swing, self.last = [], 0, [0, 0], time.monotonic()
        self.view, self.zoom, self.look = 'Whole stage', 1.0, V(0,4,-3)
        t = np.arange(int(audio.RATE*2.5)) / audio.RATE
        w = sum(a*np.sin(2*pi*f*t)*np.exp(-t*k) for f, a, k in ((220,.5,1.2), (440,.3,1.8), (523,.2,2.2), (659,.15,3)))
        self.dong = pygame.sndarray.make_sound(np.repeat((w*14000).astype(np.int16)[:, None], 2, 1))
        self.panel_ui()
        self.quality = Quality(self)
        self.accept('p', self.quality.toggle_menu); self.setFrameRateMeter(False)
        self.accept('f', self.toggle_fps); self.show_fps = False
        self.audio_browser = Browser(self, self.load_audio, ('.mp3', '.ogg', '.wav'))
        self.video_browser = Browser(self, self.load_video, ('.mp4', '.mkv', '.webm', '.avi', '.mov', '.ogv'))
        self.accept('space', self.space); self.accept('b', self.ring); self.accept('backspace', self.back)
        self.accept('wheel_up', self.wheel, [.9]); self.accept('wheel_down', self.wheel, [1.1])
        self.set_bloom(); self.camera.setPos(V(0,13,33)); self.taskMgr.add(self.tick, 'tick')
        self.world = World(self)
        for path in sys.argv[1:]:
            (self.load_audio if path.lower().endswith(('.mp3','.ogg','.wav')) else self.load_video)(path)

    # ---------- steampunk control panel ----------
    def gear(self, x, z, r, teeth):
        lines = LineSegs(); lines.setThickness(3); lines.setColor(*BRASS)
        for radius, toothed in ((r, True), (r*.45, False)):
            for i in range(teeth*4+1):
                a = i/(teeth*4)*2*pi; q = radius*(1.22 if toothed and i % 4 in (1,2) else 1)
                (lines.drawTo if i else lines.moveTo)(q*np.cos(a), 0, q*np.sin(a))
        for i in range(4):
            lines.moveTo(0,0,0); lines.drawTo(r*np.cos(i*pi/2), 0, r*np.sin(i*pi/2))
        g = self.panel.attachNewNode(lines.create()); g.setPos(x,0,z); return g

    def button(self, text, x, z, command):
        return DirectButton(parent=self.panel, text=text, scale=.046, pos=(x,0,z), command=command, frameColor=DARKBRASS,
                            text_fg=IVORY, pad=(.45,.3), relief='ridge', borderWidth=(.15,.15))

    def slider(self, label, attr, x, z, lo=0, hi=1):
        OnscreenText(label, parent=self.panel, pos=(x-.25,z-.012), scale=.042, align=TextNode.ARight, fg=IVORY)
        sl = DirectSlider(parent=self.panel, range=(lo,hi), value=getattr(self,attr), pos=(x,0,z), scale=.22, frameColor=BRASS, thumb_frameColor=IVORY)
        def changed():
            setattr(self, attr, sl['value']); self.set_bloom()
            if self.channel: self.channel.set_volume(self.volume)
        sl['command'] = changed

    def panel_ui(self):
        self.panel = DirectFrame(parent=self.a2dBottomCenter, frameColor=(.13,.08,.05,.96), frameSize=(-2,2,0,.42), state='normal')
        for z in (.41, .012): DirectFrame(parent=self.panel, frameColor=BRASS, frameSize=(-2,2,z-.008,z+.008))
        for i in range(-16, 17):
            DirectFrame(parent=self.panel, frameColor=IVORY, frameSize=(i*.104-.007, i*.104+.007, .38, .394))
        self.gears = [self.gear(-1.52,.22,.11,12), self.gear(-1.34,.1,.06,8), self.gear(1.52,.22,.11,12), self.gear(1.34,.1,.06,8)]
        self.button('Open MP3', -1.1, .3, lambda: self.audio_browser.open())
        self.button('Open video', -.78, .3, lambda: self.video_browser.open())
        self.play_btn = self.button('Play', -.5, .3, self.play); self.button('Stop', -.3, .3, self.stop)
        self.button('Ring bells', -.02, .3, self.ring); self.button('Auto bells', .31, .3, lambda: self.flip('auto_bells'))
        self.button('Notes', .58, .3, lambda: self.flip('notes_on')); self.button('Light color', .87, .3, self.recolor)
        self.button('Screen', 1.17, .3, lambda: self.screen.show() if self.screen.isHidden() else self.screen.hide())
        self.button('Performance', -.78, .18, lambda: self.quality.toggle_menu()); self.slider('Threshold', 'threshold', -.02, .18, .3, 1)
        self.slider('Sensitivity', 'sense', -.78, .085); self.slider('Volume', 'volume', -.02, .085)
        OnscreenText('Camera', parent=self.panel, pos=(.42,.12), scale=.046, fg=IVORY)
        names = ['Whole stage', 'Screen', 'Bells', *[s['label'] for s in self.secs.values()]]
        self.menu = DirectOptionMenu(parent=self.panel, scale=.05, pos=(.55,0,.11), items=names, command=self.set_view)
        self.status = OnscreenText('Open an MP3 to begin.', parent=self.a2dTopLeft, pos=(.05,-.08), scale=.045, align=TextNode.ALeft, fg=IVORY, mayChange=True)

    def set_bloom(self):
        self.glow.setShaderInput('strength', float(self.strength)); self.glow.setShaderInput('threshold', float(self.threshold))
        self.glow.setShaderInput('aspect', (self.win.getYSize()/max(1, self.win.getXSize()), 1))
    def toggle_fps(self): self.show_fps = not self.show_fps; self.setFrameRateMeter(self.show_fps)
    def space(self):
        if self.world.mode == 'stage': self.play()
        elif self.world.mode == 'room': self.world.room.play()
        elif self.world.mode == 'piano': self.world.piano.start()
    def back(self):
        if self.world.mode == 'room': self.world.room.stop(); self.world.leave_room()
        elif self.world.mode == 'piano': self.world.piano.stop(); self.world.leave_room()
        elif self.world.mode == 'stage': self.set_view('Whole stage')
    def flip(self, attr): setattr(self, attr, not getattr(self, attr))
    def recolor(self): self.tint = (self.tint+1) % len(TINTS); self.root.setColorScale(*TINTS[self.tint])

    # ---------- media ----------
    def load_audio(self, path):
        self.stop(); self.status['text'] = 'Listening to the music...'
        self.graphicsEngine.renderFrame(); self.graphicsEngine.renderFrame()
        try:
            self.sound = pygame.mixer.Sound(path); self.levels = audio.analyse(self.sound)
            self.status['text'] = os.path.basename(path) + ' ready. Space plays.'
        except (pygame.error, OSError, ValueError) as e:
            self.sound = self.levels = None; self.status['text'] = f'Could not load audio: {e}'

    def load_video(self, path):
        movie = MovieTexture('video')
        if not movie.read(Filename.fromOsSpecific(os.path.abspath(path))):
            self.status['text'] = 'Could not read that video.'; return
        self.movie = movie; movie.setLoop(True); movie.stop(); movie.setTime(0)
        self.screen.setColor(1,1,1,1); self.screen.setTexture(movie, 1); self.screen.setTexScale(TextureStage.getDefault(), movie.getTexScale())
        if self.playing and not self.paused: movie.restart()
        self.status['text'] = os.path.basename(path) + ' is on the screen.'

    def play(self):
        if not self.sound: self.status['text'] = 'Open an MP3 first.'; return
        now = time.monotonic()
        if not self.playing:
            self.channel = self.sound.play(); self.channel.set_volume(self.volume)
            self.playing, self.paused, self.start = True, False, now
            if self.movie: self.movie.setTime(0); self.movie.restart()
        elif self.paused:
            pygame.mixer.unpause(); self.start += now-self.pause_at; self.paused = False
            if self.movie: self.movie.restart()
        else:
            pygame.mixer.pause(); self.paused, self.pause_at = True, now
            if self.movie: self.movie.stop()
        self.play_btn['text'] = 'Play' if self.paused else 'Pause'

    def stop(self):
        pygame.mixer.stop(); self.playing = self.paused = False; self.channel = None; self.play_btn['text'] = 'Play'
        if self.movie: self.movie.stop(); self.movie.setTime(0)

    def ring(self):
        self.swing = [1.0, 1.0]; self.dong.set_volume(self.volume*.6); self.dong.play()

    # ---------- show ----------
    def set_view(self, name): self.view, self.zoom = name, 1.0
    def wheel(self, f):
        for b in (self.audio_browser, self.video_browser):
            if b.frame: b.scroll(-3 if f < 1 else 3); return
        self.zoom = min(1.8, max(.4, self.zoom*f))

    def aim(self):
        if self.world.mode == 'room': return self.world.room.aim()[:2]
        if self.world.mode == 'piano': return self.world.piano.aim()[:2]
        if self.world.mode != 'stage':
            x = 200 + max(-10, min(12, self.world.x))
            return V(x, 6.5, 19), V(x, 3.4, -1)
        c, off = (0,4,-3), (0,9,36)
        if self.view == 'Screen': c, off = (0,5.6,-12), (0,.5,15)
        elif self.view == 'Bells': c, off = (0,5,5), (0,3,24)
        for s in self.secs.values():
            if s['label'] == self.view:
                x = sum(p[0] for p in s['spots'])/len(s['spots']); z = sum(p[1] for p in s['spots'])/len(s['spots'])
                c, off = (x,1,z), (0,6,10)
        return V(*(c[i]+off[i]*self.zoom for i in range(3))), V(*c)

    def float_note(self, x, z):
        n = self.lit.attachNewNode('note'); n.setPos(x,1.6,z); n.setTransparency(1)
        color = random.choice(scene.GLASS[:3] + [scene.CANDLE])
        for shape, pos, size in ((ball(6),(0,0,0),(.17,.12,.1)), (box(.05,.55,.05),(.14,.27,0),(1,1,1)), (box(.24,.09,.05),(.25,.5,0),(1,1,1))):
            shape.reparentTo(n); shape.setPos(*pos); shape.setScale(*size); shape.setColor(color)
        self.floats.append([n, 0, random.random()*7])

    def tick(self, task):
        t = time.monotonic(); dt = min(t-self.last, .05); self.last = t
        self.world.update(dt); self.world.room.update(dt); self.world.piano.update(dt)
        live, hit = set(), 0
        if self.playing and not self.paused:
            now = t-self.start
            if now > self.sound.get_length(): self.stop()
            else:
                i = min(int(now*audio.FPS), len(self.levels['hit'])-1); gate = .85-self.sense*.75
                for key, (_, _, sections) in audio.GROUPS.items():
                    if self.levels[key][i] > gate: live.update(sections)
                hit = self.levels['hit'][i]
                if hit > gate+.15: live.add('perc')
        for key, sec in self.secs.items():
            for i, m in enumerate(sec['players']):
                m.setY(m.getY() + ((.3+sin(t*9+i)*.1 if key in live else 0)-m.getY())*.25)
        if self.playing and self.auto_bells and hit > .97 and max(self.swing) < .25: self.ring()
        for k, pivot in enumerate(self.bells):
            self.swing[k] *= .985 ** (dt*60)
            pivot.setR((1 if k else -1)*sin(t*4.5)*32*self.swing[k])
        self.wait -= dt
        if self.wait <= 0 and self.notes_on and live:
            self.wait = .2
            for key in live:
                spots = self.secs[key]['spots']
                for x, z in random.sample(spots, (len(spots)+5)//6): self.float_note(x, z)
        if not self.paused:
            for f in self.floats[:]:
                f[1] += dt; f[0].setY(f[0].getY()+dt*1.4); f[0].setX(f[0].getX()+sin(f[1]*3+f[2])*dt*.5); f[0].setAlphaScale(max(0, 1-f[1]/2.5))
                if f[1] > 2.5: f[0].removeNode(); self.floats.remove(f)
            if self.playing:
                for k, g in enumerate(self.gears): g.setR(g.getR() + dt*(40 if k % 2 == 0 else -70))
        pos, look = self.aim()
        self.camera.setPos(self.camera.getPos()+(pos-self.camera.getPos())*.07); self.look += (look-self.look)*.07; self.camera.lookAt(self.look)
        self.camLens.setFilmOffset(0, -self.camLens.getFilmSize()[1]*.1 if self.world.mode == 'stage' else self.camLens.getFilmSize()[1]*self.world.room.aim()[2] if self.world.mode == 'room' else self.camLens.getFilmSize()[1]*self.world.piano.aim()[2] if self.world.mode == 'piano' else 0)
        self.quality.update()
        return task.cont

if __name__ == '__main__':
    App().run()
