import struct
import os

# OBSURTON — A Broken Server
# Phase 1 arranged as a song: CHORUS -> VERSE -> BRIDGE -> CHORUS RETURN.
# The first 8 bars are completely silent for the in-game monologue.
# Original composition with a dark, unstable piano / pizzicato / organ / choir palette.

PPQ = 480
BPM = 140
BAR = 4
SILENT_BARS = 8
PHASE_BARS = 32
TOTAL_BARS = SILENT_BARS + PHASE_BARS
OUT = "Obsurton_ABS_Boss_Theme_140BPM.mid"

def vlq(value):
    value = max(0, int(value))
    result = [value & 0x7F]
    value >>= 7
    while value:
        result.insert(0, (value & 0x7F) | 0x80)
        value >>= 7
    return bytes(result)

def beat_tick(beat):
    return round(beat * PPQ)

class MidiTrack:
    def __init__(self, name, channel=None, program=None, volume=100):
        self.events = []
        self.order = 0
        self.channel = channel
        raw = name.encode("utf-8")
        self.add_tick(0, b"\xff\x03" + vlq(len(raw)) + raw)
        if channel is not None:
            if program is not None:
                self.add_tick(0, bytes([0xC0 | channel, program]))
            self.add_tick(0, bytes([0xB0 | channel, 7, volume]))
            self.add_tick(0, bytes([0xB0 | channel, 10, 64]))

    def add_tick(self, at, message):
        self.events.append((at, self.order, message))
        self.order += 1

    def add(self, beat, message):
        self.add_tick(beat_tick(beat), message)

    def note(self, pitch, start, duration, velocity=90):
        if self.channel is None or duration <= 0:
            return
        pitch = max(0, min(127, int(pitch)))
        velocity = max(1, min(127, int(velocity)))
        self.add(start, bytes([0x90 | self.channel, pitch, velocity]))
        self.add(start + duration, bytes([0x80 | self.channel, pitch, 0]))

    def chord(self, pitches, start, duration, velocity=85, spread=0.025):
        for i, pitch in enumerate(pitches):
            self.note(pitch, start + i * spread, duration, velocity - min(14, i * 2))

    def render(self, end_beat):
        self.events.sort(key=lambda event: (event[0], event[1]))
        data = bytearray()
        previous = 0
        for at, _, message in self.events:
            data.extend(vlq(at - previous))
            data.extend(message)
            previous = at
        data.extend(vlq(max(0, beat_tick(end_beat) - previous)))
        data.extend(b"\xff\x2f\x00")
        return b"MTrk" + struct.pack(">I", len(data)) + data

tracks = []
def track(name, channel, program, volume):
    item = MidiTrack(name, channel, program, volume)
    tracks.append(item)
    return item

# GM instruments: piano, electric piano, pizzicato, church organ, choir,
# violin, viola, cello, distortion guitar, picked bass, and a drum kit.
piano  = track("Grand Piano - Main Hook", 0, 0, 108)
epiano = track("Electric Piano - Unstable Echoes", 1, 4, 82)
pizz   = track("Pizzicato Strings - Nervous Pulse", 2, 45, 104)
organ  = track("Church Organ - Dark Harmony", 3, 19, 92)
choir  = track("Choir Aahs - Distant Voices", 4, 52, 86)
violin = track("Violin - Obsurton Refrain", 5, 40, 112)
viola  = track("Viola - Counter Melody", 6, 41, 96)
cello  = track("Cello - Driving Ostinato", 7, 42, 110)
guitar = track("Distortion Guitar - Phase Impact", 8, 30, 104)
bass   = track("Picked Bass - Low Foundation", 10, 34, 112)
drums  = track("Drum Kit - Phase One", 9, None, 118)

meta = MidiTrack("Tempo and Song Structure")
mpqn = round(60_000_000 / BPM)
meta.add(0, b"\xff\x51\x03" + mpqn.to_bytes(3, "big"))
meta.add(0, b"\xff\x58\x04\x04\x02\x18\x08")

def marker(bar, label):
    raw = label.encode("utf-8")
    meta.add(bar * BAR, b"\xff\x06" + vlq(len(raw)) + raw)

marker(0, "MONOLOGUE - SILENCE")
marker(8, "PHASE 1 - CHORUS")
marker(16, "PHASE 1 - VERSE")
marker(24, "PHASE 1 - BRIDGE")
marker(32, "PHASE 1 - CHORUS RETURN")
marker(40, "END OF PHASE 1")

# All musical events begin at or after bar 8 (beat 32).
# Dark D-centred harmony with a semitone clash (D / Eb) as the identity.
CHORDS = [
    [50, 53, 57, 62],  # D minor
    [51, 55, 58, 63],  # Eb
    [46, 50, 53, 58],  # Bb
    [45, 51, 55, 60],  # A diminished colour
    [50, 53, 57, 62],
    [48, 52, 55, 60],  # C
    [46, 50, 53, 58],
    [45, 51, 55, 60],
]
ROOTS = [38, 39, 34, 33, 38, 36, 34, 33]
LOW_ROOTS = [26, 27, 22, 21, 26, 24, 22, 21]

# A compact hook built from the D-Eb tritone-coloured identity.
REFRAIN = [
    (74, 0.00, 0.70), (75, 0.75, 0.25), (81, 1.00, 0.70),
    (79, 1.75, 0.45), (77, 2.25, 0.45), (75, 2.75, 0.45),
    (74, 3.25, 0.55), (69, 3.75, 0.20)
]
REFRAIN_ANSWER = [
    (86, 0.00, 0.70), (84, 1.00, 0.45), (82, 1.75, 0.45),
    (81, 2.50, 0.65), (75, 3.25, 0.45)
]
VERSE = [
    (69, 0.00, 0.45), (74, 0.50, 0.45), (77, 1.25, 0.70),
    (75, 2.00, 0.40), (74, 2.50, 0.40), (70, 3.00, 0.75)
]
BRIDGE = [
    (81, 0.00, 0.90), (82, 1.00, 0.40), (81, 1.50, 0.40),
    (75, 2.00, 0.90), (74, 3.00, 0.80)
]

def put_phrase(inst, phrase, start, transpose=0, velocity=95, gate=0.92):
    for pitch, offset, duration in phrase:
        inst.note(pitch + transpose, start + offset, duration * gate, velocity)

def hit(beat, note, velocity=100, length=0.12):
    drums.note(note, beat, length, velocity)

def harmony(bar, strength=1.0, piano_layer=True):
    idx = bar % 8
    start = bar * BAR
    chord = CHORDS[idx]
    organ.chord([n - 12 for n in chord], start, 3.65, int(55 * strength))
    cello.note(ROOTS[idx], start, 3.5, int(72 * strength))
    bass.note(LOW_ROOTS[idx], start, 2.8, int(78 * strength))
    if piano_layer:
        for i, note in enumerate(chord):
            piano.note(note + 12, start + i * 0.48, 0.34, int(56 * strength))

def piano_pulse(bar, strength=1.0):
    start = bar * BAR
    chord = CHORDS[bar % 8]
    patterns = ([0, 2, 1, 3, 2, 1, 3, 2] if bar % 2 == 0
                else [0, 1, 3, 2, 1, 3, 2, 1])
    for i, ix in enumerate(patterns):
        piano.note(chord[ix] + 12, start + i * 0.5, 0.30,
                   int((66 + (i % 3) * 5) * strength))

def pizz_pulse(bar, strength=1.0):
    start = bar * BAR
    notes = [62, 65, 63, 69, 68, 65, 75, 74]
    # Eight eighth-notes, accented in a lopsided 3+3+2 grouping.
    accents = [1.12, .78, 1.0, .78, 1.08, .78, 1.15, .86]
    for i, (note, accent) in enumerate(zip(notes, accents)):
        pizz.note(note + (12 if bar % 4 == 3 else 0),
                  start + i * 0.5, 0.24,
                  int(68 * strength * accent))

def phase_drums(bar, heavy=False):
    s = bar * BAR
    hit(s, 36, 118 if heavy else 100)
    hit(s + 1.5, 45, 92 if heavy else 72)
    hit(s + 2, 38, 112 if heavy else 94)
    hit(s + 3, 47, 98 if heavy else 78)
    if bar % 2 == 1:
        hit(s + 3.5, 51, 92 if heavy else 70)
    if heavy and bar % 4 == 3:
        hit(s + 3.5, 49, 112)

# --------------------------------------------------------------------
# MONOLOGUE: bars 0-7 intentionally contain NO musical notes.
# At 140 BPM this gives about 13.7 seconds of clean silence.
# --------------------------------------------------------------------

# CHORUS: bars 8-15. Full, memorable statement of the Obsurton hook.
for bar in range(8, 16):
    local = bar - 8
    harmony(bar, 0.92)
    piano_pulse(bar, 0.92)
    put_phrase(violin, REFRAIN if local % 2 == 0 else REFRAIN, bar * BAR,
               transpose=(0 if local < 4 else -12),
               velocity=104 if local < 4 else 100)
    put_phrase(viola, REFRAIN_ANSWER, bar * BAR,
               transpose=-12 if local < 4 else -5, velocity=66)
    if local in (1, 3, 5, 7):
        choir.chord([69, 74, 77], bar * BAR, 3.2, 52 + local * 2)
    if local >= 4:
        pizz_pulse(bar, 0.88)
        cello.note(ROOTS[bar % 8] + 7, bar * BAR + 2, 0.85, 88)
    phase_drums(bar, heavy=(local >= 6))

# VERSE: bars 16-23. More space for the vocal/character line, less dense backing.
for bar in range(16, 24):
    local = bar - 16
    harmony(bar, 0.78, piano_layer=False)
    # Piano answers the imagined vocal line instead of constantly doubling it.
    if local % 2 == 0:
        piano.chord([CHORDS[bar % 8][0] + 12,
                     CHORDS[bar % 8][2] + 12], bar * BAR + 1.5, 0.7, 72, 0.08)
    put_phrase(violin, VERSE, bar * BAR,
               transpose=(0 if local < 4 else -2), velocity=88)
    if local % 2 == 1:
        put_phrase(epiano, [(75, 0.5, .45), (81, 2.0, .75), (79, 3.0, .45)],
                   bar * BAR, velocity=65)
    pizz_pulse(bar, 0.52 if local < 4 else 0.72)
    cello.note(ROOTS[bar % 8], bar * BAR, 1.5, 90)
    cello.note(ROOTS[bar % 8] + 7, bar * BAR + 2.5, 0.7, 78)
    if local in (3, 7):
        choir.chord([69, 75], bar * BAR + 1, 2.0, 48)
    phase_drums(bar, heavy=(local >= 6))

# BRIDGE: bars 24-31. Harmony destabilises, melody climbs, then a short breath.
for bar in range(24, 32):
    local = bar - 24
    s = bar * BAR
    harmony(bar, 0.72, piano_layer=False)
    # Chromatic piano/EP clusters create the unstable, uneasy colour.
    if local % 2 == 0:
        epiano.chord([62, 63, 69, 74], s + 0.5, 1.25, 68 + local * 2, 0.06)
    else:
        piano.note(75, s + 0.5, 0.35, 72)
        piano.note(81, s + 1.0, 0.55, 78)
        piano.note(82, s + 2.0, 0.45, 76)
    put_phrase(violin, BRIDGE, s,
               transpose=(0 if local < 4 else 5), velocity=92 + local * 2)
    put_phrase(viola, [(69, 0, 1.1), (70, 1.5, .45), (75, 2.5, .8)],
               s, transpose=-12, velocity=68)
    organ.chord([50, 56, 57, 63], s, 2.6, 70 + local * 3)
    pizz_pulse(bar, 0.48 + local * 0.06)
    if local in (0, 2, 4, 6):
        hit(s, 49, 112)
        hit(s + 2, 47, 92)
    if local >= 4:
        cello.note(ROOTS[bar % 8] + 12, s + 2, 1.1, 104)
        bass.note(LOW_ROOTS[bar % 8] - 12, s, 1.6, 112)
    if local == 7:
        # A half-bar breath before the refrain returns.
        hit(s + 3.5, 36, 120)

# CHORUS RETURN: bars 32-39. Main theme returns in a higher register and full force.
for bar in range(32, 40):
    local = bar - 32
    s = bar * BAR
    harmony(bar, 1.12)
    piano_pulse(bar, 1.18)
    pizz_pulse(bar, 1.12)
    put_phrase(violin, REFRAIN, s, transpose=12 if local >= 4 else 0,
               velocity=112 if local < 4 else 120)
    put_phrase(viola, REFRAIN_ANSWER, s,
               transpose=0 if local >= 4 else -12, velocity=82)
    organ.chord([50, 56, 62, 69], s, 3.2, 82 + local * 2)
    choir.chord([69, 74, 81], s, 3.1, 64 + local * 4)
    guitar.chord([ROOTS[bar % 8] + 12,
                  ROOTS[bar % 8] + 19,
                  ROOTS[bar % 8] + 24], s, 1.25, 88 + local * 4)
    guitar.chord([ROOTS[bar % 8] + 12,
                  ROOTS[bar % 8] + 19], s + 2, 0.8, 84 + local * 3)
    cello.chord([ROOTS[bar % 8], ROOTS[bar % 8] + 7], s, 1.4, 108)
    bass.note(LOW_ROOTS[bar % 8] - 12, s, 1.55, 122)
    bass.note(LOW_ROOTS[bar % 8] - 5, s + 2, 0.9, 112)
    phase_drums(bar, heavy=True)

# End-of-phase impact at bar 40. Leave the following phase to be added later.
end_beat = TOTAL_BARS * BAR
impact = end_beat - 0.5
violin.chord([74, 75, 81, 86], impact, 0.42, 124, 0.025)
organ.chord([38, 50, 56, 62, 69], impact, 0.42, 110, 0.025)
piano.chord([38, 50, 57, 62], impact, 0.42, 112, 0.025)
bass.note(26, impact, 0.42, 127)
hit(impact, 36, 127)
hit(impact, 49, 120)

all_tracks = [meta] + tracks
chunks = [item.render(end_beat) for item in all_tracks]
header = b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), PPQ)

with open(OUT, "wb") as midi_file:
    midi_file.write(header + b"".join(chunks))

print("Generated:", OUT)
print("Tracks:", len(all_tracks))
print("Tempo:", BPM, "BPM")
print("Monologue silence:", round(SILENT_BARS * BAR * 60 / BPM, 2), "seconds")
print("Phase 1:", "Chorus -> Verse -> Bridge -> Chorus return")
print("Total duration:", round(TOTAL_BARS * BAR * 60 / BPM, 2), "seconds")
print("File size:", os.path.getsize(OUT), "bytes")
