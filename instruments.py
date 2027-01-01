"""Instrument list and sounds for the writing room. (name, midi program or drum, octave shift, colour)"""
import numpy as np
import synth, audio

def c(r, g, b): return (r, g, b, 1)
LIST = [
    ('Piano',0,0,c(.1,.07,.05)), ('Harp',46,0,c(.55,.4,.05)), ('Violin',40,0,c(.6,.08,.08)), ('Viola',41,0,c(.7,.25,.1)),
    ('Cello',42,-12,c(.45,.18,.05)), ('Double bass',43,-24,c(.3,.12,.05)),
    ('Flute',73,0,c(.05,.35,.75)), ('Piccolo',72,12,c(.1,.55,.8)), ('Oboe',68,0,c(.05,.45,.35)), ('Clarinet',71,0,c(.1,.3,.25)),
    ('Bassoon',70,-24,c(.25,.35,.1)), ('French horn',60,-12,c(.45,.1,.55)), ('Trumpet',56,0,c(.75,.1,.45)), ('Trombone',57,-12,c(.4,.05,.35)),
    ('Tuba',58,-24,c(.2,.08,.3)), ('Timpani',47,-24,c(.35,.35,.4)), ('Snare','snare',0,c(.5,.5,.55)), ('Bass drum','kick',0,c(.15,.15,.2)),
    ('Cymbal','cymbal',0,c(.65,.55,.15)), ('Triangle','triangle',0,c(.35,.6,.65)), ('Xylophone','xylo',0,c(.65,.3,.4)), ('Glockenspiel','glock',12,c(.2,.5,.6))]

def sound(index, key, seconds):
    name, program, shift, _ = LIST[index]
    synth.RATE = R = audio.RATE
    key += shift
    if isinstance(program, int):
        return synth.tone(dict(prog=program, key=key, start=0, end=seconds*1.6, vel=.8))
    f = 440 * 2 ** ((key-69)/12)
    t = np.arange(int(R * {'cymbal':1.4, 'triangle':1.2, 'glock':1.2}.get(program, .5))) / R
    hiss = np.random.uniform(-1, 1, t.size)
    s = lambda hz: np.sin(2*np.pi*hz*t)
    if program == 'snare': w = hiss*np.exp(-t*18)*.7 + s(185)*np.exp(-t*25)*.5
    elif program == 'kick': w = np.sin(2*np.pi*(45*t + 2.5*(1-np.exp(-t*30))))*np.exp(-t*9)
    elif program == 'cymbal': w = np.diff(hiss, prepend=0)*np.exp(-t*3.5)*.4
    elif program == 'triangle': w = (s(2350)+.6*s(3760)+.4*s(5900))*np.exp(-t*4)*.22
    elif program == 'xylo': w = (s(f)+.4*s(f*3))*np.exp(-t*14)*.7
    else: w = (s(f)+.35*s(f*2.76)+.15*s(f*5.4))*np.exp(-t*4)*.45
    return (w * np.minimum(t/.002, 1) * .8).astype(np.float32)
