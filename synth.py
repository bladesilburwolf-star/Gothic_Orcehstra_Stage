"""MIDI reading and a small synthesizer (one audio stem per instrument)."""
import numpy as np
RATE = 22050

def parse(data):
    if data[:4] != b'MThd': raise ValueError('That is not a MIDI file.')
    p = 8 + int.from_bytes(data[4:8], 'big'); div = int.from_bytes(data[12:14], 'big')
    if div & 0x8000: raise ValueError('SMPTE-timed MIDI is not supported.')
    events = []
    def vlq():
        nonlocal p
        v = 0
        while True:
            b = data[p]; p += 1; v = v * 128 + (b & 127)
            if not b & 128: return v
    while p + 8 <= len(data):
        kind = data[p:p+4]; end = p + 8 + int.from_bytes(data[p+4:p+8], 'big'); p += 8
        tick = run = 0
        while kind == b'MTrk' and p < min(end, len(data)):
            tick += vlq(); s = data[p]
            if s & 128: p += 1
            else: s = run
            if s == 255:
                t = data[p]; p += 1; n = vlq()
                if t == 81: events.append((tick, 'tempo', 0, int.from_bytes(data[p:p+n], 'big'), 0))
                p += n
            elif s in (240, 247): n = vlq(); p += n
            else:
                run = s; hi = s >> 4; a = data[p]; p += 1; b = 0
                if hi not in (12, 13): b = data[p]; p += 1
                events.append((tick, hi, s & 15, a, b))
        p = end
    events.sort(key=lambda e: e[0])
    sec, last, tempo = 0.0, 0, 500000
    prog, vol, pedal, open_, held, notes = {}, {}, {}, {}, [], []
    def close(n): n['end'] = max(sec, n['start'] + .05); notes.append(n)
    for tick, kind, ch, a, b in events:
        sec += (tick - last) * tempo / div / 1e6; last = tick
        if kind == 'tempo': tempo = a
        elif kind == 12: prog[ch] = a
        elif kind == 11:
            if a == 7: vol[ch] = b / 127
            if a == 64:
                pedal[ch] = b > 63
                if not pedal[ch]:
                    for n in [n for n in held if n['ch'] == ch]: held.remove(n); close(n)
        elif kind == 9 and b:
            open_.setdefault((ch, a), []).append(dict(start=sec, ch=ch, key=a, vel=b/127*vol.get(ch, .8), prog=128 if ch == 9 else prog.get(ch, 0)))
        elif kind in (8, 9) and open_.get((ch, a)):
            n = open_[ch, a].pop(0)
            held.append(n) if pedal.get(ch) else close(n)
    for n in held + [n for v in open_.values() for n in v]: close(n)
    return sorted(notes, key=lambda n: n['start'])

def tone(n):
    pg, dur = n['prog'], n['end'] - n['start']
    f = 440 * 2 ** ((n['key'] - 69) / 12)
    struck = pg < 8 or pg in (45, 46, 47, 128)
    length = .3 if pg == 128 else dur + .2
    t = np.arange(int(length * RATE), dtype=np.float32) / RATE
    if pg == 128:
        w = np.random.uniform(-1, 1, t.size) if n['key'] >= 40 else np.sin(2*np.pi*60*t)
        return (w * np.exp(-t * 18) * n['vel']).astype(np.float32)
    if 40 <= pg < 56: harm = [1, .5, .33, .25, .18]
    elif 56 <= pg < 64: harm = [1, .7, .5, .35, .2]
    elif 68 <= pg < 72: harm = [1, .1, .4, .1, .2]
    elif pg >= 72: harm = [1, .15, .05]
    else: harm = [1, .4, .15, .08]
    vib = .004 * np.sin(2*np.pi*5.5*t) * np.minimum(t * 2, 1) if 40 <= pg < 80 and pg != 45 else 0
    w = sum(a * np.sin(2*np.pi*f*(i+1)*(t + vib/5.5)) for i, a in enumerate(harm) if f*(i+1) < RATE/2)
    attack = .005 if struck else .08 if 40 <= pg < 56 else .04
    env = np.minimum(t / attack, 1) * np.clip((length - t) / .2, 0, 1)
    if struck: env = env * np.exp(-t * (1 + n['key'] / 40))
    return (w * env * n['vel'] / sum(harm)).astype(np.float32)

def stems(notes, names):
    size = int((max(n['end'] for n in notes) + 1) * RATE)
    out = {k: np.zeros(size, np.float32) for k in set(names(n['prog']) for n in notes)}
    for n in notes:
        w = tone(n); i = int(n['start'] * RATE); w = w[:size - i]
        out[names(n['prog'])][i:i+w.size] += w
    peak = max(1e-6, np.abs(sum(out.values())).max())
    return {k: np.repeat((v / peak * 30000).astype(np.int16)[:, None], 2, 1) for k, v in out.items()}

def demo():
    out = []
    def add(prog, key, start, length, vel=.6): out.append(dict(prog=prog, key=key, start=start, end=start+length, vel=vel))
    for b, c in enumerate([(60, 64, 67), (65, 69, 72), (67, 71, 74), (60, 64, 67)]):
        s = b * 2.4
        for p, k, v in [(42, c[0]-24, .7), (43, c[0]-24, .5), (41, c[0], .5), (60, c[1]-12, .4), (68, c[1], .3)]: add(p, k, s, 2.3, v)
        add(47, c[0]-24, s, .6, .9)
        for i in range(8):
            add(0, c[i % 3]+12, s+i*.3, .3)
            if i % 2 == 0: add(40, c[i//2 % 3]+12, s+i*.3, .55); add(73, c[(i//2+1) % 3]+24, s+i*.3, .5, .4)
    return sorted(out, key=lambda n: n['start'])
