"""Turns an MP3 into per-section activity levels (by frequency range, 20 frames a second)."""
import numpy as np, pygame
RATE, FPS = 44100, 20
GROUPS = {  # name: (low Hz, high Hz, sections)
    'bass': (35, 150, ('bass','tuba','timpani')),
    'low':  (150, 400, ('vc','bassoon','trombone','horn')),
    'mid':  (400, 1600, ('v1','v2','va','clarinet','oboe','trumpet','piano')),
    'high': (1600, 9000, ('flute','piccolo','harp','keys'))}

def analyse(sound):
    a = pygame.sndarray.array(sound).astype(np.float32)
    mono = a.mean(axis=1) if a.ndim > 1 else a
    hop, size = RATE // FPS, 4096
    mono = np.pad(mono, (0, size))
    win = np.hanning(size).astype(np.float32)
    spec = np.array([np.abs(np.fft.rfft(mono[i:i+size] * win)) for i in range(0, len(mono)-size, hop)])
    freq = np.fft.rfftfreq(size, 1/RATE)
    def norm(v): return np.clip(v / max(1e-6, np.percentile(v, 95)), 0, 1.2)
    levels = {k: norm(spec[:, (freq >= lo) & (freq < hi)].mean(1)) for k, (lo, hi, _) in GROUPS.items()}
    # sudden rises in energy drive percussion and the bells
    levels['hit'] = norm(np.maximum(np.diff(spec, axis=0, prepend=spec[:1]), 0).sum(1))
    return levels
