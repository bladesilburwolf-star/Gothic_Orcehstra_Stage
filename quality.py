"""Detail textures, shading, floor reflections and the Performance menu."""
import json, os
import numpy as np
from panda3d.core import Texture, Shader, BitMask32, SamplerState
from direct.gui.DirectGui import DirectFrame, DirectButton, DirectSlider, OnscreenText

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'settings.json')
EFFECTS = (('textures','Detail textures'), ('shading','Rich shading'), ('reflect','Floor reflections'), ('glow','Glow'))
PRESETS = {'Low': dict(textures=(0,.6), shading=(0,.5), reflect=(0,.3), glow=(0,.5)),
           'Medium': dict(textures=(1,.6), shading=(1,.5), reflect=(0,.3), glow=(1,.35)),
           'High': dict(textures=(1,.85), shading=(1,.8), reflect=(1,.45), glow=(1,.35))}
HIDE = BitMask32.bit(5)   # things the reflection camera skips

def noise(seed, cells):
    g = np.random.RandomState(seed).rand(cells, cells)
    t = np.arange(256) * cells / 256; i = t.astype(int); f = t - i; f = f*f*(3-2*f); j = (i+1) % cells
    a = g[i][:, i]*(1-f) + g[i][:, j]*f; b = g[j][:, i]*(1-f) + g[j][:, j]*f
    return a*(1-f[:, None]) + b*f[:, None]

def texture(kind):
    y, x = np.mgrid[0:256, 0:256] / 256
    n = noise(1,8)*.5 + noise(2,32)*.3 + noise(3,128)*.2
    if kind == 'stone':     # offset blocks with dark mortar
        row = np.floor(y*4); u = (x*2 + (row % 2)*.5) % 1
        v = .65 + n*.7 - .45*(((y*4) % 1 < .06) | (u < .03))
    elif kind == 'wood': v = .6 + .25*np.sin(x*60 + noise(4,8)*14) + n*.35
    elif kind == 'marble': v = 1.15 - .55*np.exp(-np.abs(np.sin((x+y)*9 + n*11))*7) + (n-.5)*.35
    elif kind == 'metal': v = .75 + noise(5,128).mean(0)[None, :]*.35 + n*.25
    else: v = .7 + n*.6
    data = (np.clip(v/1.5, 0, 1)*255).astype(np.uint8)
    tex = Texture(kind); tex.setup2dTexture(256, 256, Texture.TUnsignedByte, Texture.FLuminance)
    tex.setRamImage(data.tobytes()); tex.setMinfilter(SamplerState.FT_linear_mipmap_linear); tex.setAnisotropicDegree(4)
    return tex

VERT = """#version 120
uniform mat4 p3d_ModelViewProjectionMatrix, p3d_ModelMatrix, p3d_ModelMatrixInverseTranspose;
attribute vec4 p3d_Vertex, p3d_Color; attribute vec3 p3d_Normal;
varying vec3 pos, nrm; varying vec4 col, clip;
void main() {
  gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex; clip = gl_Position; col = p3d_Color;
  pos = (p3d_ModelMatrix * p3d_Vertex).xyz; nrm = (p3d_ModelMatrixInverseTranspose * vec4(p3d_Normal, 0.0)).xyz;
}
"""
FRAG = """#version 120
uniform sampler2D detail, mirror; uniform vec4 p3d_ColorScale; uniform vec3 camPos;
uniform float texAmt, shadeAmt, reflectAmt, isFloor;
uniform vec3 roomLamps, pianoLight;
varying vec3 pos, nrm; varying vec4 col, clip;
vec3 lamp(vec3 at, vec3 tint, vec3 n) {
  vec3 d = at - pos; float r = length(d);
  return tint * max(dot(n, d / r), 0.0) / (1.0 + r * r * 0.025);
}
void main() {
  vec3 n = normalize(nrm), eye = normalize(camPos - pos);
  if (dot(n, eye) < 0.0) n = -n;
  vec3 w = abs(n); w /= w.x + w.y + w.z;
  vec3 p = pos * 0.25;
  float t = texture2D(detail, p.yz).r * w.x + texture2D(detail, p.xz).r * w.y + texture2D(detail, p.xy).r * w.z;
  vec3 base = col.rgb * mix(1.0, t * 1.5, texAmt);
  vec3 sun = normalize(vec3(0.25, -0.65, 0.72));
  vec3 plain = vec3(0.4, 0.38, 0.45) + vec3(0.65, 0.58, 0.48) * max(dot(n, sun), 0.0);
  vec3 rich = mix(vec3(0.16, 0.14, 0.2), vec3(0.34, 0.34, 0.46), n.z * 0.5 + 0.5)
            + vec3(0.6, 0.52, 0.42) * max(dot(n, sun), 0.0)
            + lamp(vec3(13.5, -1.5, 4.5), vec3(1.5, 0.8, 0.3), n) + lamp(vec3(-13.5, -1.5, 4.5), vec3(1.5, 0.8, 0.3), n)
            + lamp(vec3(0.0, 10.0, 7.0), vec3(0.5, 0.65, 1.3), n);
  rich *= mix(0.55, 1.0, clamp(pos.z / 2.5 + isFloor, 0.0, 1.0));
  vec3 c = base * mix(plain, rich, shadeAmt);
  c += vec3(1.0, 0.85, 0.6) * pow(max(dot(n, normalize(sun + eye)), 0.0), 40.0) * 0.45 * shadeAmt;
  if (pos.x < -300.0) {
    vec3 room = pianoLight * (lamp(vec3(-400.0, -3.0, 9.0), vec3(2.6), n) + lamp(vec3(-412.0, 3.0, 7.0), vec3(1.8), n) + lamp(vec3(-389.0, 2.0, 7.0), vec3(1.8), n));
    c = c * 0.4 + base * (room + pianoLight * 0.12);
  } else if (pos.x < -150.0) {
    vec3 room = roomLamps.x * lamp(vec3(-202.2, 0.0, 4.2), vec3(1.4, 0.9, 0.4), n)
              + roomLamps.y * lamp(vec3(-209.3, 2.5, 6.0), vec3(2.0, 1.2, 0.6), n)
              + roomLamps.z * lamp(vec3(-200.0, 2.0, 8.0), vec3(2.2, 1.7, 1.1), n);
    c = c * 0.45 + base * room;
  }
  if (isFloor > 0.5 && reflectAmt > 0.0 && n.z > 0.9) {
    vec2 uv = clip.xy / clip.w * 0.5 + 0.5; uv.y = 1.0 - uv.y;
    uv += (t - 0.66) * 0.006 * texAmt;
    vec3 m = texture2D(mirror, uv).rgb * 0.4;
    for (int i = -1; i <= 1; i += 2)
      m += (texture2D(mirror, uv + vec2(float(i) * 0.003, 0.0)).rgb + texture2D(mirror, uv + vec2(0.0, float(i) * 0.005)).rgb) * 0.15;
    float fresnel = 0.55 + 0.45 * pow(1.0 - eye.z, 3.0);
    c = mix(c, m, reflectAmt * fresnel);
  }
  gl_FragColor = vec4(c * p3d_ColorScale.rgb, 1.0);
}
"""

class Quality:
    def __init__(self, app):
        self.app, self.panel = app, None
        self.on, self.amount = {}, {}
        self.use(PRESETS['Medium'])
        try:
            with open(FILE) as f: saved = json.load(f)
            self.use({k: saved[k] for k, _ in EFFECTS})
        except (OSError, ValueError, KeyError): pass

        root = app.root
        self.mirror = Texture(); self.mirror.setWrapU(SamplerState.WMClamp); self.mirror.setWrapV(SamplerState.WMClamp)
        self.buffer = app.win.makeTextureBuffer('reflection', 640, 380, self.mirror)
        self.cam = app.makeCamera(self.buffer, lens=app.camLens.makeCopy()) if self.buffer else None
        if self.cam: self.cam.reparentTo(app.render); self.cam.node().setCameraMask(HIDE); self.buffer.setClearColor(app.win.getClearColor()); self.buffer.setSort(-100)
        root.setShader(Shader.make(Shader.SL_GLSL, VERT, FRAG))
        root.setShaderInput('detail', texture('grain')); root.setShaderInput('mirror', self.mirror)
        root.setShaderInput('isFloor', 0.0); root.setShaderInput('roomLamps', (1.0, 1.0, 1.0)); root.setShaderInput('pianoLight', (1.0, 0.8, 0.6)); root.setShaderInput('camPos', app.camera.getPos())
        for pattern, kind in (('stone','stone'), ('floor','marble'), ('pivot','metal'), ('belfry','wood')):
            tex = texture(kind)
            for node in root.findAllMatches('**/' + pattern): node.setShaderInput('detail', tex)
        floor = root.find('**/floor'); floor.setShaderInput('isFloor', 1.0); floor.hide(HIDE)
        app.lit.setShaderOff(1)
        self.apply()

    def use(self, preset):
        for k, (on, amount) in preset.items(): self.on[k], self.amount[k] = bool(on), amount

    def value(self, k): return float(self.amount[k]) if self.on[k] else 0.0

    def apply(self):
        r = self.app.root
        r.setShaderInput('texAmt', self.value('textures')); r.setShaderInput('shadeAmt', self.value('shading'))
        r.setShaderInput('reflectAmt', self.value('reflect') if self.cam else 0.0)
        if self.cam: self.buffer.setActive(self.value('reflect') > 0)   # costs nothing while off
        self.app.strength = self.value('glow') * 2; self.app.set_bloom()

    def update(self):
        """Keep the reflection camera mirrored under the floor."""
        app = self.app; p = app.camera.getPos()
        app.root.setShaderInput('camPos', p)
        if not self.cam: return
        look = app.look
        self.cam.setPos(p.x, p.y, -p.z); self.cam.lookAt(look.x, look.y, -look.z)
        offset = app.camLens.getFilmOffset(); lens = self.cam.node().getLens()
        lens.setFov(app.camLens.getFov()); lens.setFilmOffset(offset[0], -offset[1])

    def save(self):
        try:
            with open(FILE, 'w') as f: json.dump({k: (self.on[k], self.amount[k]) for k, _ in EFFECTS}, f)
        except OSError: pass

    def toggle_menu(self):
        if self.panel:
            self.panel.destroy(); self.panel = None; self.save(); return
        self.panel = DirectFrame(frameColor=(.13,.08,.05,.96), frameSize=(-.8,.8,-.4,.5), pos=(0,0,.2), state='normal')
        style = dict(parent=self.panel, scale=.05, frameColor=(.24,.15,.07,1), text_fg=(1,.92,.7,1), pad=(.4,.25))
        OnscreenText('Performance', parent=self.panel, pos=(0,.4), scale=.07, fg=(1,.85,.5,1))
        for i, (key, label) in enumerate(EFFECTS):
            z = .27 - i*.12
            OnscreenText(label, parent=self.panel, pos=(-.52,z-.012), scale=.046, fg=(1,.92,.7,1))
            b = DirectButton(text='On' if self.on[key] else 'Off', pos=(-.15,0,z), **style)
            def flip(k=key, b=b): self.on[k] = not self.on[k]; b['text'] = 'On' if self.on[k] else 'Off'; self.apply()
            b['command'] = flip
            s = DirectSlider(parent=self.panel, range=(0,1), value=self.amount[key], pos=(.37,0,z), scale=.32, frameColor=(.62,.45,.19,1))
            def slide(k=key, s=s): self.amount[k] = s['value']; self.apply()
            s['command'] = slide
        def preset(name): self.use(PRESETS[name]); self.toggle_menu(); self.toggle_menu()
        for i, name in enumerate(PRESETS): DirectButton(text=name, pos=(-.5+i*.3,0,-.28), command=preset, extraArgs=[name], **style)
        DirectButton(text='Close', pos=(.55,0,-.28), command=self.toggle_menu, **style)
