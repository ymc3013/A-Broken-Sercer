import struct
import os

# OBSURTON — A Broken Server
# Original piano / pizzicato boss theme with an unstable, chromatic character.
# Arrangement: silent monologue -> refrain -> verse -> bridge -> refrain return.

PPQ = 480
BPM = 140
BAR = 4
SILENT_BARS = 8
SECTION_BARS = 8
TOTAL_BARS = SILENT_BARS + SECTION_BARS * 4
OUT = "Obsurton_ABS_Boss_Theme_140BPM.mid"

def vlq(value):
    value = max(0, int(value))
    out = [value & 0x7f]
    value >>= 7
    while value:
        out.insert(0, (value & 0x7f) | 0x80)
        value >>= 7
    return bytes(out)

def tick(beat):
    return round(beat * PPQ)

class Track:
    def __init__(self, name, channel=None, program=None, volume=100):
        self.events = []
        self.order = 0
        self.channel = channel
        raw = name.encode()
        self.add_tick(0, b"\xff\x03" + vlq(len(raw)) + raw)
        if channel is not None:
            if program is not None:
                self.add_tick(0, bytes([0xc0 | channel, program]))
            self.add_tick(0, bytes([0xb0 | channel, 7, volume]))
            self.add_tick(0, bytes([0xb0 | channel, 10, 64]))

    def add_tick(self, at, msg):
        self.events.append((at, self.order, msg))
        self.order += 1

    def add(self, beat, msg):
        self.add_tick(tick(beat), msg)

    def note(self, pitch, start, dur, vel=85):
        if self.channel is None or dur <= 0:
            return
        pitch = max(0, min(127, int(pitch)))
        vel = max(1, min(127, int(vel)))
        self.add(start, bytes([0x90 | self.channel, pitch, vel]))
        self.add(start + dur, bytes([0x80 | self.channel, pitch, 0]))

    def chord(self, pitches, start, dur, vel=75, spread=0.035):
        for i, p in enumerate(pitches):
            self.note(p, start + i * spread, dur, vel - min(16, i * 2))

    def render(self, end):
        self.events.sort(key=lambda e: (e[0], e[1]))
        data = bytearray()
        prev = 0
        for at, _, msg in self.events:
            data.extend(vlq(at - prev))
            data.extend(msg)
            prev = at
        data.extend(vlq(max(0, tick(end) - prev)))
        data.extend(b"\xff\x2f\x00")
        return b"MTrk" + struct.pack(">I", len(data)) + data

tracks = []
def make_track(name, ch, program, volume):
    t = Track(name, ch, program, volume)
    tracks.append(t)
    return t

piano = make_track("Grand Piano - Main Theme", 0, 0, 112)
pizz = make_track("Pizzicato Strings - Interlocking Pulse", 1, 45, 103)
ep = make_track("Electric Piano - Chromatic Replies", 2, 5, 82)
organ = make_track("Church Organ - Sustained Dissonance", 3, 19, 78)
choir = make_track("Choir - Distant Accent", 4, 52, 72)
cello = make_track("Cello - Low Counterline", 5, 42, 91)

meta = Track("Tempo and Sections")
mpqn = round(60000000 / BPM)
meta.add(0, b"\xff\x51\x03" + mpqn.to_bytes(3, "big"))
meta.add(0, b"\xff\x58\x04\x04\x02\x18\x08")

def marker(bar, label):
    b = label.encode()
    meta.add(bar * BAR, b"\xff\x06" + vlq(len(b)) + b)

marker(0, "MONOLOGUE - COMPLETE SILENCE")
marker(8, "PHASE 1 - REFRAIN")
marker(16, "PHASE 1 - VERSE")
marker(24, "PHASE 1 - BRIDGE")
marker(32, "PHASE 1 - REFRAIN RETURN")
marker(40, "END")

# D-centred progression with semitone shifts and unresolved dominant colours.
CHORDS = [
    [50, 53, 57, 62],   # D minor
    [51, 55, 58, 63],   # Eb colour
    [46, 50, 53, 58],   # Bb
    [45, 51, 55, 60],   # A altered
    [50, 53, 57, 62],
    [48, 52, 55, 60],   # C
    [47, 50, 53, 58],   # Bb with chromatic bass colour
    [45, 51, 55, 60],
]
ROOTS = [38, 39, 34, 33, 38, 36, 35, 33]

# Two-bar melodic cells: related shapes, but altered endings and rhythmic gaps.
# This is newly composed material, not a transcription of the reference.
HOOK_A = [
    (74,0,.42),(77,.5,.34),(81,1.0,.62),(79,1.75,.28),
    (75,2.0,.38),(74,2.5,.34),(69,3.0,.72),
    (72,4.0,.32),(75,4.5,.34),(80,5.0,.58),(78,5.75,.28),
    (74,6.0,.38),(73,6.5,.34),(69,7.0,.72)
]
HOOK_B = [
    (74,0,.30),(75,.5,.28),(81,1.0,.55),(84,1.75,.30),
    (82,2.25,.32),(79,2.75,.30),(75,3.25,.55),
    (77,4.0,.32),(81,4.5,.30),(84,5.0,.58),(82,5.75,.28),
    (78,6.0,.34),(75,6.5,.30),(74,7.0,.72)
]
VERSE_A = [
    (69,0,.55),(74,.75,.32),(77,1.5,.65),(75,2.5,.30),
    (72,3.0,.55),(70,4.0,.34),(74,4.5,.30),(77,5.25,.62),
    (73,6.25,.30),(69,6.75,.80)
]
BRIDGE_A = [
    (81,0,.72),(82,.9,.28),(81,1.5,.35),(75,2.0,.62),
    (78,3.0,.30),(80,3.5,.32),(84,4.0,.75),(82,5.0,.28),
    (81,5.5,.35),(75,6.0,.55),(74,7.0,.72)
]

def put_melody(pattern, start, transpose=0, vel=95, gate=1.0):
    for p, off, dur in pattern:
        piano.note(p + transpose, start + off, dur * gate, vel)

def chord_bed(bar, amount=1.0, sustained=True):
    s = bar * BAR
    chord = CHORDS[(bar - 8) % 8]
    if sustained:
        organ.chord([n - 12 for n in chord], s, 3.75, int(43 * amount))
    # Sparse, staggered piano chord tones: not block-chord pounding.
    for i, p in enumerate(chord):
        if i in (0, 2, 3):
            piano.note(p + 12, s + [0.0, .62, 1.28, 2.15][i],
                       .26, int(48 * amount))

def pizz_pattern(bar, amount=1.0, variation=0):
    s = bar * BAR
    # Eighth-note interlock, with rests and displaced accents.
    base = [62, 69, 65, 72, 68, 74, 65, 70]
    patterns = [
        [(0,.0),(1,.5),(2,1.0),(3,1.5),(4,2.0),(5,2.5),(6,3.0),(7,3.5)],
        [(0,.0),(2,.75),(1,1.0),(3,1.5),(4,2.25),(5,2.5),(7,3.0)],
        [(0,.0),(1,.5),(3,1.25),(2,1.5),(4,2.0),(6,2.75),(5,3.0),(7,3.5)],
        [(0,.0),(1,.5),(2,1.0),(4,1.75),(3,2.0),(5,2.5),(6,3.0)]
    ]
    for j, (ix, off) in enumerate(patterns[(bar + variation) % 4]):
        p = base[(ix + (bar % 3)) % len(base)]
        if bar % 4 == 3 and j % 3 == 0:
            p += 12
        pizz.note(p, s + off, .20 if j % 2 else .27,
                  int((65 + (j % 3) * 7) * amount))

def piano_counter(bar, amount=1.0):
    s = bar * BAR
    chord = CHORDS[(bar - 8) % 8]
    # Arpeggiated broken-chord figure with changing contour.
    seqs = [
        [0,2,1,3,2,0,3],
        [2,1,3,0,2,3],
        [0,1,3,2,1,3,0],
        [3,2,1,2,0,3]
    ]
    seq = seqs[bar % 4]
    times = [0,.55,1.0,1.5,2.15,2.65,3.25]
    for i, ix in enumerate(seq):
        piano.note(chord[ix] + 12, s + times[i], .22,
                   int((57 + (i % 3) * 5) * amount))

def low_line(bar, amount=1.0):
    s = bar * BAR
    root = ROOTS[(bar - 8) % 8]
    cello.note(root, s, 1.15, int(72 * amount))
    cello.note(root + 7, s + 2.15, .72, int(62 * amount))
    if bar % 2:
        cello.note(root + 12, s + 3.25, .48, int(55 * amount))

# 8 bars of absolute silence: no notes before beat 32.
# REFRAIN — bold statement, piano carries the memorable line.
for b in range(8, 16):
    local = b - 8
    s = b * BAR
    chord_bed(b, .95)
    put_melody(HOOK_A if local < 4 else HOOK_B, s,
               transpose=(0 if local < 4 else -2),
               vel=103 if local < 4 else 98)
    pizz_pattern(b, .92, local)
    piano_counter(b, .72)
    low_line(b, .86)
    if local in (1, 3, 5, 7):
        ep.chord([69, 75, 80], s + 2.5, .85, 55, .07)
    if local in (3, 7):
        choir.chord([69, 74, 81], s + 1.0, 2.4, 43)

# VERSE — melody becomes more conversational; accompaniment thins out.
for b in range(16, 24):
    local = b - 16
    s = b * BAR
    chord_bed(b, .72, sustained=(local % 2 == 0))
    pat = VERSE_A if local % 2 == 0 else [
        (70,0,.35),(74,.5,.35),(79,1.25,.62),(77,2.25,.3),
        (74,2.75,.5),(72,4.0,.35),(75,4.5,.3),(78,5.25,.58),
        (75,6.25,.3),(70,6.75,.8)]
    put_melody(pat, s, transpose=(0 if local < 4 else -1), vel=84)
    pizz_pattern(b, .55 if local < 4 else .68, 1)
    low_line(b, .68)
    # Electric piano answers in the gaps rather than doubling the lead.
    if local % 2 == 1:
        ep.note(81, s + 1.0, .42, 62)
        ep.note(78, s + 2.25, .38, 57)
        ep.note(75, s + 3.0, .55, 60)
    if local in (3, 7):
        choir.chord([69, 75], s + 2.0, 1.8, 38)

# BRIDGE — unstable rising sequence, more chromatic tension, then a short breath.
for b in range(24, 32):
    local = b - 24
    s = b * BAR
    chord_bed(b, .66, sustained=(local not in (3, 7)))
    put_melody(BRIDGE_A, s, transpose=(0 if local < 4 else 2),
               vel=88 + local * 2)
    # A rising, displaced pizzicato figure.
    pizz_pattern(b, .48 + local * .055, 2)
    low_line(b, .62 + local * .035)
    if local % 2 == 0:
        ep.chord([62, 63, 69, 74], s + .5, 1.15, 58 + local, .055)
    else:
        ep.note(75, s + .25, .30, 66)
        ep.note(82, s + 1.0, .48, 72)
        ep.note(81, s + 2.25, .62, 69)
    if local in (2, 5):
        choir.chord([69, 74, 75], s + 1.0, 2.2, 42)
    if local == 7:
        # Last beat is deliberately left open before the return.
        pass

# REFRAIN RETURN — same identity, altered octave and denser counterpoint.
for b in range(32, 40):
    local = b - 32
    s = b * BAR
    chord_bed(b, 1.12)
    put_melody(HOOK_A if local < 4 else HOOK_B, s,
               transpose=(0 if local < 4 else 12), vel=112)
    pizz_pattern(b, 1.12, 3)
    piano_counter(b, 1.08)
    low_line(b, 1.12)
    # Higher electric-piano replies make the final statement widen.
    if local in (1, 3, 5, 7):
        ep.chord([81, 84, 87], s + 2.0, .8, 66, .06)
    organ.chord([50, 56, 62, 69], s, 3.25, 55 + local * 2)
    if local in (3, 7):
        choir.chord([69, 74, 81], s + .5, 2.7, 48 + local * 2)

# Final unresolved impact at the end of bar 40.
end_beat = TOTAL_BARS * BAR
impact = end_beat - .5
piano.chord([50, 57, 62, 63, 69], impact, .42, 116, .025)
organ.chord([38, 50, 56, 62, 69], impact, .42, 100, .025)
cello.note(26, impact, .42, 110)
pizz.chord([74, 75, 81], impact, .35, 96, .025)

all_tracks = [meta] + tracks
chunks = [t.render(end_beat) for t in all_tracks]
header = b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), PPQ)
with open(OUT, "wb") as f:
    f.write(header + b"".join(chunks))

print("Generated:", OUT)
print("Tracks:", len(all_tracks))
print("Tempo:", BPM, "BPM")
print("Monologue silence:", round(SILENT_BARS * BAR * 60 / BPM, 2), "seconds")
print("Structure: Refrain -> Verse -> Bridge -> Refrain return")
print("Duration:", round(TOTAL_BARS * BAR * 60 / BPM, 2), "seconds")
print("Size:", os.path.getsize(OUT), "bytes")
