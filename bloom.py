"""Glow filter: adds light only around pixels brighter than the threshold."""
from panda3d.core import Shader, Texture, SamplerState
from direct.filter.FilterManager import FilterManager

VERT = """#version 120
uniform mat4 p3d_ModelViewProjectionMatrix;
attribute vec4 p3d_Vertex; attribute vec2 p3d_MultiTexCoord0; varying vec2 uv;
void main() { gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex; uv = p3d_MultiTexCoord0; }
"""
FRAG = """#version 120
uniform sampler2D tex; uniform float strength, threshold; uniform vec2 aspect; varying vec2 uv;
void main() {
  vec3 base = texture2D(tex, uv).rgb, glow = vec3(0.0);
  float total = 0.0;
  for (int r = 1; r <= 4; r++) for (int i = 0; i < 12; i++) {
    float a = (float(i) + 0.5 * float(r)) * 0.5235988, w = 1.0 / float(r);
    vec3 c = texture2D(tex, uv + vec2(cos(a), sin(a)) * float(r) * 0.0055 * aspect).rgb;
    float lum = dot(c, vec3(0.3, 0.6, 0.1));
    glow += c * smoothstep(threshold, threshold + 0.15, lum) * w; total += w;
  }
  gl_FragColor = vec4(base + glow / total * strength * 2.0, 1.0);
}
"""

def make(base):
    tex = Texture(); tex.setWrapU(SamplerState.WMClamp); tex.setWrapV(SamplerState.WMClamp)
    quad = FilterManager(base.win, base.cam).renderSceneInto(colortex=tex)
    quad.setShader(Shader.make(Shader.SL_GLSL, VERT, FRAG)); quad.setShaderInput('tex', tex)
    return quad
