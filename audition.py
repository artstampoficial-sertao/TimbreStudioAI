"""Original generic harmony test phrases. No program changes or device writes."""
from pathlib import Path
import struct

KEYS = ("C","Db","D","Eb","E","F","F#","G","Ab","A","Bb","B")
CADENCES = {"I–V–vi–IV":(0,4,5,3), "I–IV–V–I":(0,3,4,0), "ii–V–I–I":(1,4,0,0)}
MAJOR = (0,2,4,5,7,9,11)
SPELLINGS = dict(zip(KEYS, ("C D E F G A B","Db Eb F Gb Ab Bb C","D E F# G A B C#",
"Eb F G Ab Bb C D","E F# G# A B C# D#","F G A Bb C D E","F# G# A# B C# D# E#",
"G A B C D E F#","Ab Bb C Db Eb F G","A B C# D E F# G#","Bb C D Eb F G A","B C# D# E F# G# A#")))
MINOR_DEGREES = {1,2,5}

def make_progression(key="C", cadence="I–V–vi–IV", bpm=72, velocity=65, channels=(1,)):
    if key not in KEYS or cadence not in CADENCES:
        raise ValueError("Tonalidade ou cadência inválida.")
    if type(bpm) is not int or not 40<=bpm<=160 or type(velocity) is not int or not 30<=velocity<=95:
        raise ValueError("Use andamento de 40 a 160 BPM e intensidade de 30 a 95.")
    if not channels or any(type(c) is not int or not 1<=c<=16 for c in channels) or len(set(channels))!=len(channels):
        raise ValueError("Informe canais MIDI únicos de 1 a 16.")
    root = 60 + KEYS.index(key)
    ticks = 480
    events, chords = [], []
    for bar, degree in enumerate(CADENCES[cadence]):
        r = root + MAJOR[degree]
        # Keep each basic chord in the same practical range.
        while r>71: r-=12
        n=(r-12,r,r+(3 if degree in MINOR_DEGREES else 4),r+7)
        chords.append(dict(root=SPELLINGS[key].split()[degree], quality="m" if degree in MINOR_DEGREES else "", notes=n))
        first=bar*4*ticks
        last=first+4*ticks-120
        for c in channels:
            events.extend((first,c,k,velocity) for k in n)
            events.extend((last,c,k,0) for k in n)
    return {"key":key,"cadence":cadence,"bpm":bpm,"velocity":velocity,"channels":tuple(channels),
            "ticks":ticks,"events":sorted(events),"chords":chords}

def _vlq(n):
    result=[n & 127]
    while n>>7:
        n >>= 7
        result.insert(0,(n&127)|128)
    return bytes(result)

def write_midi(progression, path):
    """Standard MIDI file, format 0; tempo and note events only."""
    tempo=round(60_000_000/progression["bpm"])
    track=bytearray(b"\x00\xff\x51\x03"+tempo.to_bytes(3,"big"))
    last=0
    for tick,ch,note,vel in progression["events"]:
        track.extend(_vlq(tick-last))
        track.extend((0x90+(ch-1) if vel else 0x80+(ch-1),note,vel))
        last=tick
    track.extend(b"\x00\xff\x2f\x00")
    header=b"MThd"+struct.pack(">IHHH",6,0,1,progression["ticks"])
    Path(path).write_bytes(header+b"MTrk"+struct.pack(">I",len(track))+track)

def play_events(progression, send, cancel):
    active=set()
    last=0
    try:
        for tick,ch,note,vel in progression["events"]:
            if cancel.wait((tick-last)*60/progression["bpm"]/progression["ticks"]):
                return "interrompido"
            if vel:
                # Record first so a partial transport failure is still cleaned up.
                active.add((ch,note))
                send("note_on",ch-1,note,vel)
            else:
                send("note_off",ch-1,note,0)
                active.discard((ch,note))
            last=tick
        return "concluído"
    finally:
        for ch,note in active:
            try: send("note_off",ch-1,note,0)
            except Exception: pass

def play_hardware(progression, port, cancel):
    import mido
    if port not in mido.get_output_names():
        raise ValueError("Porta MIDI não disponível.")
    with mido.open_output(port, autoreset=False) as output:
        return play_events(progression, lambda t,c,n,v:output.send(mido.Message(t,channel=c,note=n,velocity=v)),cancel)
