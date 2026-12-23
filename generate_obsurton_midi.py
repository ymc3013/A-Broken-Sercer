import struct
import os

# OBSURTON — A Broken Server
# Original boss theme, composed around a recurring D / Eb / A motif.
# 140 BPM, 4/4, 64 bars. MIDI Type 1; no external Python packages required.
# For realistic playback, load a good orchestral / rock soundfont in your DAW.

PPQ = 480
BPM = 140
OUT = "Obsurton_ABS_Boss_Theme_140BPM.mid"
BAR = 4

def vlq(value):
    value = max(0, int(value))
    buf = [value & 0x7f]
    value >>= 7
    while value:
        buf.insert(0, (value & 0x7f) | 0x80)
        value >>= 7
    return bytes(buf)

def tick(beat):
    return round(beat * PPQ)

class Track:
    def __init__(self, name, channel=None, program=None, volume=100):
        self.events = []
        self.serial = 0
        self.channel = channel
        name_b = name.encode("utf-8")
        self.add(0, b"\xff\x03" + vlq(len(name_b)) + name_b)
        if channel is not None:
            if program is not None:
                self.add(0, bytes([0xC0 | channel, program]))
            self.add(0, bytes([0xB0 | channel, 7, volume]))
            self.add(0, bytes([0xB0 | channel, 10, 64]))

    def add(self, at, msg):
        self.events.append((tick(at), self.serial, msg))
        self.serial += 1

    def note(self, pitch, at, length, velocity=90):
        if self.channel is None or length <= 0:
            return
        pitch = max(0, min(127, int(pitch)))
        velocity = max(1, min(127, int(velocity)))
        start, end = tick(at), tick(at + length)
        self.add(at, bytes([0x90 | self.channel, pitch, velocity]))
        # note-off has a slightly lower ordering priority at same tick
        self.events.append((end, self.serial, bytes([0x80 | self.channel, pitch, 0])))
        self.serial += 1

    def chord(self, pitches, at, length, velocity=85, spread=0.0):
        for i, pitch in enumerate(pitches):
            self.note(pitch, at + i * spread, length, velocity - min(12, i * 2))

    def render(self, end_beat):
        self.events.sort(key=lambda item: (item[0], item[1]))
        data = bytearray()
        previous = 0
        for at, _, msg in self.events:
            data.extend(vlq(at - previous))
            data.extend(msg)
            previous = at
        data.extend(vlq(max(0, tick(end_beat) - previous)))
        data.extend(b"\xff\x2f\x00")
        return b"MTrk" + struct.pack(">I", len(data)) + data

tracks = []
def make_track(name, ch, program, volume=100):
    obj = Track(name, ch, program, volume)
    tracks.append(obj)
    return obj

# General MIDI patches chosen to echo the reference palette:
# grand/electric piano, pizzicato, church organ, choir, strings, guitar, bass and drums.
piano = make_track("Grand Piano - Obsurton Motif", 0, 0, 108)
epiano = make_track("Electric Piano - Dissonant Replies", 1, 4, 88)
pizz = make_track("Pizzicato Strings - Nervous Ostinato", 2, 45, 104)
organ = make_track("Church Organ - Shadow Chords", 3, 19, 94)
choir = make_track("Choir Aahs - Distant Layer", 4, 52, 86)
violins = make_track("Violins - Main Theme", 5, 48, 112)
viola = make_track("Violas - Counterline", 6, 48, 100)
cello = make_track("Cellos - Rhythmic Drive", 7, 42, 112)
guitar = make_track("Distortion Guitar - Final Assault", 8, 30, 106)
bass = make_track("Picked Bass - Low Foundation", 10, 34, 116)
drums = make_track("Drum Kit - Impact and Drive", 9, None, 120)

meta = Track("Tempo and Song Sections")
mpqn = round(60000000 / BPM)
meta.add(0, b"\xff\x51\x03" + mpqn.to_bytes(3, "big"))
meta.add(0, b"\xff\x58\x04\x04\x02\x18\x08")
def marker(bar, label):
    raw = label.encode()
    meta.add(bar * BAR, b"\xff\x06" + vlq(len(raw)) + raw)

for b, name in [
    (0, "I - Something in the Dark"),
    (8, "II - Obsurton Theme"),
    (24, "III - The Hunt"),
    (40, "IV - System Collapse"),
    (48, "V - Final Assault"),
    (64, "End - The Shadow Remains")
]:
    marker(b, name)

# D Phrygian colour: D, Eb, F, G, A, Bb, C.
# The D-Eb-A cell is the signature. The melody develops it rather than looping it.
THEME_A = [
    (74,0,.75),(75,.75,.25),(81,1,.75),(79,1.75,.5),
    (77,2.25,.5),(75,2.75,.5),(74,3.25,.5),(69,3.75,.25)
]
THEME_B = [
    (70,0,.75),(74,.75,.5),(75,1.25,.5),(81,1.75,1.0),
    (84,2.75,.5),(82,3.25,.5),(81,3.75,.25)
]
THEME_C = [
    (86,0,.75),(84,.75,.5),(81,1.25,.5),(79,1.75,.75),
    (77,2.5,.5),(75,3,.5),(74,3.5,.5)
]

# Harmonic plan (one chord per bar): Dm(add b2), Bb, F/A, C,
# Dm, Eb, Bb, A(b9). Voicings are deliberately open and dark.
CHORDS = [
    [50,53,57,62], [46,50,53,58], [45,53,57,60], [48,52,55,60],
    [50,53,57,62], [51,55,58,63], [46,50,53,58], [45,51,55,60]
]
ROOTS = [38,34,33,36,38,39,34,33]
BASS_ROOTS = [26,22,21,24,26,27,22,21]

def put_melody(track, phrase, start, transpose=0, vel=95, gate=.92):
    for pitch, offset, length in phrase:
        track.note(pitch + transpose, start + offset, length * gate, vel)

def drum(at, pitch, velocity=100, length=.12):
    drums.note(pitch, at, length, velocity)

def chord_bed(bar, intensity=1.0):
    idx = bar % 8
    root = ROOTS[idx]
    voicing = CHORDS[idx]
    s = bar * BAR
    # low strings and organ hold the harmony; piano adds a broken-chord figure
    cello.note(root, s, 3.65, int(72 * intensity))
    organ.chord([p - 12 for p in voicing], s, 3.7, int(58 * intensity), .025)
    for j, p in enumerate(voicing):
        piano.note(p + 12, s + j * .5, .42, int(55 * intensity))
    bass.note(BASS_ROOTS[idx], s, 2.8, int(76 * intensity))

def piano_figure(bar, intensity=1.0):
    s = bar * BAR
    chord = CHORDS[bar % 8]
    # Syncopated 8th-note broken chord, with a different inversion each bar.
    order = [0,2,1,3,2,1,3,2] if bar % 2 == 0 else [0,1,3,2,1,3,2,1]
    for i, ix in enumerate(order):
        p = chord[ix] + 12
        piano.note(p, s + i * .5, .34, int((65 + (i % 3) * 5) * intensity))

def pizz_pattern(bar, intensity=1.0):
    s = bar * BAR
    # Uneven 3+3+2 pulse gives a stalking feel instead of a straight dance loop.
    pitches = [62,65,63,69,68,65,75,74]
    offsets = [0,.5,1,1.5,2,2.5,3,3.5]
    for i, (p, off) in enumerate(zip(pitches, offsets)):
        pizz.note(p + (12 if bar % 4 == 3 else 0), s + off, .28,
                  int((62 + (i % 4) * 7) * intensity))

# I — 8 bars: sparse, ominous, with a recognisable three-note warning.
for bar in range(8):
    s = bar * BAR
    root = ROOTS[bar]
    bass.note(BASS_ROOTS[bar], s, 3.2, 54 + bar * 2)
    cello.note(root, s, 3.0, 52 + bar * 2)
    if bar in (0,4):
        piano.chord([50,57,62], s + 1.5, 1.1, 54, .08)
        choir.chord([69,74], s + 2.0, 1.5, 42)
    if bar in (2,6):
        organ.chord([50,56,62,69], s + 1, 2.6, 50)
        pizz.note(62, s + 3, .4, 52)
    if bar == 3:
        put_melody(piano, [(74,0,.7),(75,.75,.25),(81,1,.9)], s + 1, vel=62)
    if bar == 7:
        put_melody(violins, [(74,0,.7),(75,.75,.25),(81,1,.9),(79,2,.8)], s, vel=70)
    if bar in (0,4):
        drum(s,  timp_dummy := 49, 72)
    if bar in (3,7):
        drum(s + 3,  cymbal_dummy := 57, 68)

# II — 16 bars: full statement of the theme, with answering violin and piano lines.
for bar in range(8,24):
    local = bar - 8
    chord_bed(bar, .95)
    piano_figure(bar, .88)
    if local % 4 == 0:
        put_melody(violins, THEME_A, bar * BAR, vel=100)
    elif local % 4 == 1:
        put_melody(violins, THEME_B, bar * BAR, vel=98)
    elif local % 4 == 2:
        put_melody(violins, THEME_C, bar * BAR, vel=96)
    else:
        put_melody(violins, THEME_A, bar * BAR, transpose=-12, vel=94)
    # A true answering line, not merely the melody doubled in thirds.
    answer = [(86,0,1.1),(84,1.5,.75),(82,2.5,.5),(81,3.25,.6)]
    put_melody(viola, answer, bar * BAR, transpose=(-12 if local < 8 else 0), vel=67)
    if local % 2 == 1:
        choir.chord([69,74,77], bar * BAR, 3.4, 48 + local * 2)
    if local >= 8:
        pizz_pattern(bar, .8)
        cello.note(ROOTS[bar % 8], bar * BAR + 2, 1.1, 92)

# III — 16 bars: hunt. Piano ostinato, pizzicato 3+3+2, bass movement and guitar accents.
for bar in range(24,40):
    s = bar * BAR
    chord_bed(bar, 1.05)
    piano_figure(bar, 1.12)
    pizz_pattern(bar, 1.12)
    # Short cello ostinato changes contour with the harmony.
    root = ROOTS[bar % 8]
    for off, p in [(0,root),(1.5,root+7),(2.5,root+3)]:
        cello.note(p, s + off, .72, 106)
    bass.note(BASS_ROOTS[bar % 8], s, 1.35, 118)
    bass.note(BASS_ROOTS[bar % 8] + 7, s + 2.5, .85, 104)
    if bar % 2 == 0:
        guitar.chord([root + 12, root + 19, root + 24], s + 1.5, .65, 72)
        organ.chord([50,56,62,69], s, 1.5, 75)
    if bar % 4 == 3:
        put_melody(violins, THEME_B, s, transpose=12, vel=104)
    # Drums: kick, low tom, snare and cymbal accents, varied every other bar.
    drum(s, 36, 118)
    drum(s + 1.5, 45, 92)
    drum(s + 2, 38, 112)
    drum(s + 3, 47, 98)
    if bar % 2 == 1:
        drum(s + 3.5, 51, 84)
    if bar % 4 == 0:
        drum(s, 49, 112)

# IV — 8 bars: collapse. The melody falls apart into fragments; leave a real gap.
collapse = [86,84,81,79,75,74,70,69]
for i, pitch in enumerate(collapse):
    bar = 40 + i
    s = bar * BAR
    chord_bed(bar, .72)
    violins.note(pitch, s + .25, 1.25, 96 - i * 4)
    viola.note(pitch - 12, s + 1.5, 1.0, 72)
    epiano.chord([62,63,69], s + 2.5, .55, 62 + i * 3, .06)
    if i in (0,2,4,6):
        organ.chord([50,56,57,63], s, 2.6, 84)
        guitar.chord([38,45,51], s + 2, 1.1, 90)
        drum(s, 49, 120)
        drum(s + 2, 47, 104)
    if i in (3,7):
        choir.chord([69,75,81], s, 3.0, 66)

# Bar 47: silence except for one isolated low impact at the very end.
drum(47 * BAR + 3.5, 36, 120)
bass.note(26, 47 * BAR + 3.5, .35, 105)

# V — 16 bars: final assault. Theme returns higher, now with guitar and full ensemble.
for bar in range(48,64):
    s = bar * BAR
    local = bar - 48
    chord_bed(bar, 1.18)
    piano_figure(bar, 1.28)
    pizz_pattern(bar, 1.2)
    phrase = [THEME_A, THEME_B, THEME_C, THEME_A][local % 4]
    trans = 12 if local >= 8 else 0
    put_melody(violins, phrase, s, transpose=trans, vel=min(124,108 + local))
    # Brass-like weight comes from organ + low guitar rather than a generic heroic fanfare.
    root = ROOTS[bar % 8]
    guitar.chord([root + 12, root + 19, root + 24], s, 1.35, 92 + (local % 3) * 7)
    guitar.chord([root + 12, root + 19], s + 2, .8, 84)
    cello.chord([root, root + 7], s, 1.5, 112)
    cello.chord([root, root + 7], s + 2, 1.0, 104)
    organ.chord([50,56,62,69], s, 2.8, 82)
    choir.chord([69,74,81], s, 3.3, 60 + (local // 4) * 7)
    bass.note(BASS_ROOTS[bar % 8] - 12, s, 1.6, 126)
    bass.note(BASS_ROOTS[bar % 8] - 5, s + 2, 1.0, 116)
    drum(s, 36, 127)
    drum(s + 1, 45, 98)
    drum(s + 2, 38, 122)
    drum(s + 3, 47, 108)
    if local % 2 == 0:
        drum(s + 3.5, 51, 94)
    if local % 4 == 3:
        drum(s + 3.5, 49, 116)

# Final hit: a compact, dissonant cluster centred on D / Eb / A.
# Avoid spraying every pitch into every instrument; each section gets its own voicing.
violins.chord([74,75,81,86], 252, 3.4, 126, .035)
viola.chord([62,69,75], 252, 3.2, 112, .04)
piano.chord([38,50,57,62,69], 252, 3.3, 118, .025)
organ.chord([38,50,56,62,69], 252, 3.6, 108, .03)
choir.chord([69,74,81], 252, 3.5, 94, .05)
guitar.chord([38,45,51,57], 252, 2.8, 118, .025)
cello.chord([26,38,45], 252, 3.2, 122, .03)
bass.note(26, 252, 3.5, 127)
drum(252, 36, 127)
drum(252, 49, 127)
drum(254, 51, 110)

all_tracks = [meta] + tracks
end_beat = 256
chunks = [item.render(end_beat) for item in all_tracks]
header = b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), PPQ)
with open(OUT, "wb") as handle:
    handle.write(header + b"".join(chunks))

print("Generated:", OUT)
print("Tracks:", len(all_tracks))
print("Tempo:", BPM, "BPM")
print("Length:", round(end_beat * 60 / BPM), "seconds")
print("Size:", os.path.getsize(OUT), "bytes")
