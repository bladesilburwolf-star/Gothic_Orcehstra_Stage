"""In-app MIDI file browser (no Tk or desktop dialogs needed)."""
import os
from direct.gui.DirectGui import DirectButton, DirectFrame, OnscreenText
from panda3d.core import TextNode

ROWS = 14

class Browser:
    def __init__(self, base, on_pick, types):
        self.types = types
        self.base, self.on_pick, self.frame = base, on_pick, None
        self.folder, self.top = os.path.expanduser('~'), 0

    def button(self, text, x, z, cmd, args=()):
        return DirectButton(parent=self.frame, text=text, scale=.048, pos=(x,0,z), command=cmd, extraArgs=list(args),
                            text_align=TextNode.ALeft, frameColor=(.35,.12,.08,1), text_fg=(1,.95,.85,1), pad=(.3,.2))

    def open(self):
        self.close()
        self.frame = DirectFrame(frameColor=(.1,.04,.03,.97), frameSize=(-1,.6,-.9,.9), state='normal')
        try:
            entries = [e for e in os.scandir(self.folder) if not e.name.startswith('.')]
            items = sorted((not e.is_dir(), e.name.lower(), e.name) for e in entries
                           if e.is_dir() or e.name.lower().endswith(self.types))
        except OSError:
            items = []
        self.count = len(items)
        OnscreenText(self.folder[-60:], parent=self.frame, pos=(-.95,.8), scale=.045, align=TextNode.ALeft, fg=(1,.85,.5,1))
        for x, text, cmd in ((-.93,'Up folder',self.up), (-.6,'Home',self.home), (-.37,'Previous',lambda: self.scroll(-ROWS)),
                             (-.06,'Next',lambda: self.scroll(ROWS)), (.38,'Close',self.close)):
            self.button(text, x, .69, cmd)
        for i, (is_file, _, label) in enumerate(items[self.top:self.top+ROWS]):
            text = label if len(label) < 58 else label[:55]+'...'
            self.button(text if is_file else text+'/', -.93, .55-i*.098, self.pick, (label,))
        if not items:
            OnscreenText('No folders or matching files here.', parent=self.frame, pos=(-.2,0), scale=.05, fg=(1,1,1,1))

    def close(self):
        if self.frame: self.frame.destroy(); self.frame = None
    def scroll(self, step):
        self.top = max(0, min(self.top+step, max(0, self.count-ROWS))); self.open()
    def go(self, folder):
        self.folder, self.top = folder, 0
        self.base.taskMgr.doMethodLater(0, lambda task: self.open(), 'browse')
    def up(self): self.go(os.path.dirname(self.folder))
    def home(self): self.go(os.path.expanduser('~'))
    def pick(self, label):
        path = os.path.join(self.folder, label)
        if os.path.isdir(path): self.go(path)
        else: self.close(); self.on_pick(path)
