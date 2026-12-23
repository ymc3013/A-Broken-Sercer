import struct
import os

# OBSURTON — original orchestral boss theme
# 140 BPM, D Phrygian-inspired, 64 bars, MIDI Type 1.
# Use an orchestral soundfont / sample library in your DAW for realistic audio.

PPQ = 480
BPM = 140
OUT = "Obsurton_ABS_Boss_Theme_140BPM.mid"

def vlq(n):
    n = max(0, int(n))
    out = [n & 0x7f]
    n >>= 7
    while n:
        out.insert(0, (n & 0x7f) | 0x80)
        n >>= 7
    return bytes(out)

def beat_tick(b):
    return round(b * PPQ)

class MidiTrack:
    def __init__(self, name, ch=None, program=None, volume=100):
        self.events, self.order = [], 0
        raw = name.encode()
        self.add(0, b"\xff\x03" + vlq(len(raw)) + raw)
        self.ch = ch
        if ch is not None:
            if program is not None:
                self.add(0, bytes([0xc0 | ch, program]))
            self.add(0, bytes([0xb0 | ch, 7, volume]))

    def add(self, tick, data):
        self.events.append((int(tick), self.order, data))
        self.order += 1

    def note(self, pitch, start, dur, vel=90):
        if self.ch is None:
            return
        pitch = max(0, min(127, int(pitch)))
        vel = max(1, min(127, int(vel)))
        a, b = beat_tick(start), beat_tick(start + dur)
        self.add(a, bytes([0x90 | self.ch, pitch, vel]))
        self.add(b, bytes([0x80 | self.ch, pitch, 0]))

    def chord(self, pitches, start, dur, vel=90, spread=0):
        for i, p in enumerate(pitches):
            self.note(p, start + i * spread, dur, vel - min(i * 2, 12))

    def render(self, end):
        self.events.sort(key=lambda e: (e[0], e[1]))
        data, last = bytearray(), 0
        for tick, _, msg in self.events:
            data.extend(vlq(tick - last))
            data.extend(msg)
            last = tick
        data.extend(vlq(max(0, beat_tick(end) - last)))
        data.extend(b"\xff\x2f\x00")
        return b"MTrk" + struct.pack(">I", len(data)) + data

tracks = []
def track(name, ch, program, volume=100):
    t = MidiTrack(name, ch, program, volume)
    tracks.append(t)
    return t

# GM orchestral patches. Timpani is pitched on channel 10 (not drum channel 10).
v1 = track("Violins I - Theme", 0, 48, 112)       # String Ensemble 1
v2 = track("Violins II - Counterline", 1, 49, 100)
viola = track("Violas - Inner Pulse", 2, 48, 105)
cello = track("Cellos - Ostinato", 3, 48, 118)
bass = track("Double Basses - Foundation", 4, 43, 120)
horn = track("French Horns - Harmonic Power", 5, 60, 115)
trumpet = track("Trumpets - Accents", 6, 56, 108)
tbn = track("Trombones - Low Brass", 7, 57, 118)
tuba = track("Tuba - Bass Weight", 8, 58, 120)
timp = track("Timpani - Pitched Impacts", 10, 47, 115)
perc = track("Orchestral Percussion - GM Drums", 9, None, 120)

meta = MidiTrack("Tempo - Form - Markers")
mpqn = round(60000000 / BPM)
meta.add(0, b"\xff\x51\x03" + mpqn.to_bytes(3, "big"))
meta.add(0, b"\xff\x58\x04\x04\x02\x18\x08")
def marker(bar, label):
    b = label.encode()
    meta.add(beat_tick(bar * 4), b"\xff\x06" + vlq(len(b)) + b)

marker(0, "I - The Presence")
marker(8, "II - The Obsurton Motif")
marker(24, "III - Hunt")
marker(40, "IV - Collapse")
marker(48, "V - Final Assault")
marker(64, "End - Unresolved")

# Pitch language: D, Eb, F, G, A, Bb, C with chromatic Eb/A tension.
# Theme is a deliberate phrase, not a random note cluster.
theme = [
    (74, 0, 1.0), (75, 1.0, 0.5), (81, 1.5, 1.0),
    (79, 2.5, 0.5), (77, 3.0, 0.5), (75, 3.5, 0.5),
    (74, 4.0, 1.5), (69, 5.5, 0.5), (70, 6.0, 1.0),
    (75, 7.0, 1.0)
]
# Chord roots and voicings: Dm(b2), Bb, C, Eb, then dominant tension.
progressions = [
    ([38, 45, 50, 53], [62, 65, 69]),
    ([34, 41, 46, 50], [62, 65, 70]),
    ([36, 43, 48, 53], [60, 64, 67]),
    ([39, 46, 51, 55], [63, 67, 70]),
]

# I — low, measured introduction. The motif is foreshadowed by fragments.
for bar in range(8):
    s = bar * 4
    root = [38, 34, 36, 39][bar % 4]
    bass.note(root - 12, s, 3.7, 66 + bar * 3)
    cello.note(root, s, 2.8, 65 + bar * 3)
    if bar in (2, 6):
        horn.chord([50, 57, 62], s + 2, 1.5, 62)
    if bar in (3, 7):
        v1.note([74, 75][bar == 7], s + 2.5, 1.0, 72)
        v2.note(69, s + 3, 0.7, 55)
    if bar in (0, 4):
        timp.note(38, s, 1.0, 78)
        perc.note(49, s, 0.5, 82)

# II — state the actual theme twice, with a countermelody and harmonic movement.
for repeat in range(2):
    base = 32 + repeat * 16
    for phrase in range(2):
        phrase_start = base + phrase * 8
        for p, offset, dur in theme:
            v1.note(p + (12 if repeat else 0), phrase_start + offset,
                    dur * 0.92, 94 + repeat * 8)
        # Counterline: longer notes answer the theme, not just doubled pitches.
        answer = [(86, 0.0, 1.5), (84, 2.0, 1.0), (82, 3.5, 1.0),
                  (81, 5.0, 1.0), (79, 6.5, 1.2)]
        for p, off, dur in answer:
            v2.note(p + (0 if repeat else -12), phrase_start + off,
                    dur, 70 + repeat * 8)
        # A moving inner harmony gives the phrase direction.
        for i, p in enumerate([62, 65, 69, 70, 69, 65, 63, 62]):
            viola.note(p, phrase_start + i, 0.82, 72 + (i % 3) * 5)

# Harmonic bed beneath the theme: one chord per two bars.
for i, (low, upper) in enumerate(progressions * 2):
    s = 32 + i * 4
    horn.chord(upper, s, 3.6, 78 + (i % 2) * 8)
    cello.chord(low[:3], s, 3.2, 86)
    bass.note(low[0] - 12, s, 3.5, 94)
    tuba.note(low[0] - 24, s, 3.0, 72)

# III — hunt: an ostinato with a defined 3+3+2 accent grouping.
ost = [62, 65, 63, 69, 68, 65, 75, 74]
for bar in range(24, 40):
    s = bar * 4
    for i, p in enumerate(ost):
        at = s + i * 0.5
        v1.note(p + 12, at, 0.34, 88 + (i % 3) * 8)
        viola.note(p, at + 0.08, 0.28, 72)
    # Low strings answer on changing beats; avoid a generic four-on-the-floor loop.
    for off, pitch in [(0, 38), (1.5, 38), (2.5, 41)]:
        cello.note(pitch, s + off, 0.72, 112)
    bass.note(26 if bar % 2 == 0 else 27, s, 1.7, 120)
    bass.note(33, s + 2.5, 0.8, 108)
    if bar % 2 == 0:
        horn.chord([50, 56, 62, 69], s, 1.1, 106)
        tbn.chord([38, 45, 51], s + 2, 0.85, 112)
    trumpet.chord([74, 75], s + 3.0, 0.45, 90 + (bar % 3) * 8)
    timp.note(38, s, 0.65, 110)
    perc.note(49, s, 0.45, 118)
    perc.note(51, s + 1.5, 0.25, 92)
    perc.note(49, s + 2.5, 0.35, 108)

# IV — collapse: broad descending line, dissonant brass swells, then a real gap.
collapse_line = [86, 84, 81, 79, 75, 74, 70, 69]
for i, p in enumerate(collapse_line):
    at = 160 + i * 2
    v1.note(p, at, 1.65, 105 - i * 3)
    v2.note(p - 12, at + 0.25, 1.3, 82)
    viola.note([62, 63, 65][i % 3], at, 1.6, 80)
    if i % 2 == 0:
        horn.chord([50, 56, 57, 63], at, 1.5, 112)
        tbn.chord([38, 45, 51], at, 1.5, 115)
        timp.note(38, at, 0.8, 118)
        perc.note(49, at, 0.6, 120)

# One-bar silence at bar 44 (beat 176), then a short isolated impact.
timp.note(26, 180, 0.7, 120)
perc.note(49, 180, 0.5, 127)

# V — final assault: theme returns in a higher register over a changing bass line.
for bar in range(48, 64):
    s = bar * 4
    phrase_bar = (bar - 48) % 4
    for p, off, dur in theme:
        # Keep recognisable contour while varying the last phrase.
        pitch = p + (12 if bar >= 56 else 0)
        if bar >= 60 and off >= 5:
            pitch += 2
        v1.note(pitch, s + off, dur * 0.82, min(127, 103 + (bar - 48)))
    for i, p in enumerate([86, 84, 82, 81]):
        v2.note(p + (12 if bar >= 56 else 0), s + i * 1.0 + 0.5,
                0.72, 82 + (bar % 3) * 5)
    root = [26, 27, 34, 33][phrase_bar]
    bass.note(root, s, 1.8, 127)
    bass.note(root + 7, s + 2, 1.2, 118)
    cello.chord([root + 12, root + 19], s, 1.5, 120)
    cello.chord([root + 12, root + 19], s + 2, 1.1, 112)
    horn.chord([50, 56, 62, 69], s, 1.4, 116)
    tbn.chord([38, 45, 51], s + 2, 1.1, 120)
    trumpet.chord([74, 81, 86], s + 3, 0.55, 112)
    timp.note(38, s, 0.75, 127)
    perc.note(49, s, 0.5, 127)
    perc.note(51, s + 1, 0.25, 100)
    perc.note(49, s + 2, 0.5, 120)

# Final unresolved chord: strong cadence energy, deliberately no clean resolution.
final = [26, 27, 38, 50, 56, 57, 63, 69, 74, 75, 81, 86]
for t in [v1, v2, viola, cello, bass, horn, trumpet, tbn, tuba]:
    t.chord(final, 252, 3.6, 127, spread=0.025)
timp.note(26, 252, 2.8, 127)
perc.note(49, 252, 1.2, 127)

all_tracks = [meta] + tracks
end = 256
chunks = [t.render(end) for t in all_tracks]
header = b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), PPQ)
with open(OUT, "wb") as f:
    f.write(header + b"".join(chunks))

print("Generated:", OUT)
print("Tracks:", len(all_tracks))
print("Duration: about", round(end * 60 / BPM), "seconds")
print("Size:", os.path.getsize(OUT), "bytes")
