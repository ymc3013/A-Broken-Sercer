import struct
import os

PPQ = 480
BPM = 140
OUTPUT = "Obsurton_ABS_Boss_Theme_140BPM.mid"

def ticks(beats):
    return int(beats * PPQ)

def vlq(value):
    value = max(0, int(value))
    buffer = value & 0x7F
    result = []
    while True:
        value >>= 7
        if value:
            buffer <<= 8
            buffer |= (value & 0x7F) | 0x80
        else:
            break
    while True:
        result.append(buffer & 0xFF)
        if buffer & 0x80:
            buffer >>= 8
        else:
            break
    return bytes(result)

class Track:
    def __init__(self, name, channel=0, program=None, volume=100):
        self.name = name
        self.channel = channel
        self.events = []
        self.order = 0
        encoded = name.encode("utf-8")
        self.add_raw(0, b"\xff\x03" + vlq(len(encoded)) + encoded)
        if program is not None:
            self.add_raw(0, bytes([0xC0 | channel, program]))
        self.add_raw(0, bytes([0xB0 | channel, 7, volume]))

    def add_raw(self, tick, data):
        self.events.append((int(tick), self.order, data))
        self.order += 1

    def note(self, pitch, start, duration, velocity=90):
        pitch = max(0, min(127, int(pitch)))
        velocity = max(1, min(127, int(velocity)))
        start_tick = ticks(start)
        end_tick = ticks(start + duration)
        self.add_raw(start_tick, bytes([0x90 | self.channel, pitch, velocity]))
        self.add_raw(end_tick, bytes([0x80 | self.channel, pitch, 0]))

    def chord(self, pitches, start, duration, velocity=90):
        for pitch in pitches:
            self.note(pitch, start, duration, velocity)

    def build(self, end_tick):
        self.events.sort(key=lambda event: (event[0], event[1]))
        data = bytearray()
        previous = 0
        for tick, _, event_data in self.events:
            data.extend(vlq(tick - previous))
            data.extend(event_data)
            previous = tick
        data.extend(vlq(max(0, end_tick - previous)))
        data.extend(b"\xff\x2f\x00")
        return b"MTrk" + struct.pack(">I", len(data)) + data

tracks = {}

def add_track(name, channel, program, volume=100):
    tracks[name] = Track(name, channel, program, volume)
    return tracks[name]

strings1 = add_track("Violins I - Aggressive Ostinato", 0, 40, 110)
strings2 = add_track("Violins II - Dissonant Layers", 1, 40, 100)
violas = add_track("Violas - Tremolo", 2, 41, 105)
cellos = add_track("Cellos - Rhythmic Drive", 3, 42, 115)
basses = add_track("Double Basses - Low Pulse", 4, 43, 120)
horns = add_track("French Horns - Heavy Clusters", 5, 60, 115)
trumpets = add_track("Trumpets - Sharp Accents", 6, 56, 110)
trombones = add_track("Trombones - Low Brass", 7, 57, 120)
tuba = add_track("Tuba - Sub Foundation", 8, 58, 120)
timpani = add_track("Timpani - Impact", 9, 47, 115)
percussion = add_track("Orchestral Percussion", 9, None, 120)

meta = Track("Tempo and Sections")
tempo = int(60000000 / BPM)
meta.add_raw(0, b"\xff\x51\x03" + bytes([
    (tempo >> 16) & 255, (tempo >> 8) & 255, tempo & 255
]))
meta.add_raw(0, b"\xff\x58\x04\x04\x02\x18\x08")

def marker(beat, name):
    encoded = name.encode("utf-8")
    meta.add_raw(ticks(beat), b"\xff\x06" + vlq(len(encoded)) + encoded)

marker(0, "I - Oppressive Emergence")
marker(56, "II - Fractured Ostinato")
marker(126, "III - Violent Breakdown")
marker(186, "IV - Chaotic Ascent")
marker(280, "END - Unresolved")

low_cluster = [26, 27, 33, 34, 38]
ostinato = [62, 63, 69, 68, 62, 57, 58, 63]

# I - Oppressive Emergence
for beat in [0, 16, 32, 44]:
    basses.chord(low_cluster[:3], beat, 7.5, 75)
    cellos.chord([38, 45, 46], beat, 7, 70)
    horns.chord([50, 56, 57], beat, 6, 60)

for beat, pitch in [(8, 86), (20, 81), (36, 75), (48, 86)]:
    strings2.note(pitch, beat, 3.5, 65)
    violas.note(pitch - 12, beat, 3, 60)

for beat in [0, 16, 32, 48]:
    timpani.note(36, beat, 0.7, 95)
    percussion.note(49, beat, 0.5, 100)

# II - Fractured Ostinato
for bar in range(14):
    start = 56 + bar * 5
    for i, pitch in enumerate(ostinato):
        beat = start + i * 0.625
        if beat < 126:
            velocity = 75 + ((bar * 7 + i * 9) % 35)
            strings1.note(pitch + 12, beat, 0.42, velocity)
            strings2.note(pitch + 19, beat + 0.12, 0.3,
                           max(55, velocity - 15))

    for offset in [0, 1.25, 2.5, 3.75]:
        beat = start + offset
        if beat < 126:
            cellos.note(38, beat, 0.8, 110)
            basses.note(26, beat, 0.9, 115)

    for offset in [0, 2.5]:
        beat = start + offset
        if beat < 126:
            horns.chord([50, 56, 57, 63], beat, 0.7, 105)
            trombones.chord([38, 45, 51], beat, 0.8, 110)
            timpani.note(36, beat, 0.5, 115)
            percussion.note(49, beat, 0.4, 120)

    percussion.note(51, start + 1.25, 0.25, 85)
    percussion.note(51, start + 3.75, 0.25, 90)

# III - Violent Breakdown
for track in [horns, trombones, tuba]:
    track.chord([38, 50, 56, 57, 63], 126, 2.5, 127)

basses.chord([26, 33, 38], 126, 3, 127)
timpani.note(36, 126, 1, 127)
percussion.note(49, 126, 0.8, 127)

# Intentional silence from beat 136 to 144.
for beat in range(144, 186):
    if beat % 2 == 0:
        strings1.chord([74, 75, 81], beat, 0.35, 115)
        strings2.chord([62, 63, 69], beat + 0.2, 0.3, 95)
    if beat % 4 == 0:
        cellos.note(38, beat, 0.8, 120)
        basses.note(26, beat, 0.8, 125)
        trombones.chord([38, 45, 56], beat, 0.8, 115)
        timpani.note(36, beat, 0.5, 120)
    if beat % 4 == 2:
        percussion.note(51, beat, 0.3, 105)

# IV - Chaotic Ascent
for bar in range(19):
    start = 186 + bar * 5
    for i in range(10):
        beat = start + i * 0.5
        if beat < 280:
            pitch = ostinato[(i + bar) % len(ostinato)]
            velocity = min(127, 88 + bar * 2 + i * 2)
            strings1.note(pitch + 12, beat, 0.32, velocity)
            strings2.note(pitch + 19, beat + 0.08, 0.25,
                           max(65, velocity - 20))

    for offset in [0, 1.25, 2.5, 3.75]:
        beat = start + offset
        if beat < 280:
            basses.note(26, beat, 0.9, 127)
            cellos.note(38, beat, 0.75, 120)
            trombones.chord([38, 50, 56], beat, 0.7, 115)

    if bar % 2 == 0:
        horns.chord([50, 56, 57, 63, 69], start, 1.5, 120)
        trumpets.chord([74, 75, 81], start + 0.5, 0.6, 115)

    for offset in [0, 2.5]:
        beat = start + offset
        if beat < 280:
            timpani.note(36, beat, 0.6, 127)
            percussion.note(49, beat, 0.5, 127)

    percussion.note(51, start + 1.25, 0.25, 100)
    percussion.note(51, start + 3.75, 0.25, 110)

# Final unresolved climax
final_chord = [26, 27, 38, 50, 56, 57, 63, 74, 75, 81]
for track in [strings1, strings2, violas, cellos, basses,
              horns, trumpets, trombones, tuba]:
    track.chord(final_chord, 276, 3.5, 127)

timpani.note(36, 276, 2, 127)
percussion.note(49, 276, 1.5, 127)

# Export MIDI
end_tick = ticks(280)
track_bytes = [meta.build(end_tick)]
track_bytes.extend(track.build(end_tick) for track in tracks.values())

header = b"MThd" + struct.pack(">IHHH", 6, 1, len(track_bytes), PPQ)
with open(OUTPUT, "wb") as midi_file:
    midi_file.write(header + b"".join(track_bytes))

print("Generated:", OUTPUT)
print("File size:", os.path.getsize(OUTPUT), "bytes")
