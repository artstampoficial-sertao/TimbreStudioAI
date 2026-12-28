import tempfile
from pathlib import Path
import unittest
import audition

class FakeCancel:
    def __init__(self,after=10_000):
        self.count=0;self.after=after
    def wait(self,duration):
        self.count+=1
        return self.count>self.after

class AuditionTests(unittest.TestCase):
    def test_all_keys_cadences(self):
        for k in audition.KEYS:
            for c in audition.CADENCES:
                p=audition.make_progression(k,c,channels=(1,2))
                self.assertEqual(len(p["chords"]),4)
                self.assertEqual(len(p["events"]),64)
                self.assertTrue(all(0<=n<=127 and 0<=v<=127 for _,_,n,v in p["events"]))
    def test_chords(self):
        p=audition.make_progression()
        self.assertEqual([x["root"]+x["quality"] for x in p["chords"]],["C","G","Am","F"])
        self.assertEqual(p["chords"][2]["notes"][2]-p["chords"][2]["notes"][1],3)
    def test_midi_file(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.mid";audition.write_midi(audition.make_progression(),p)
            b=p.read_bytes()
            self.assertEqual(b[:4],b"MThd");self.assertEqual(b[14:18],b"MTrk")
            self.assertEqual(int.from_bytes(b[18:22],"big"),len(b)-22)
            try:import mido
            except ImportError:return
            messages=list(mido.MidiFile(p).tracks[0])
            self.assertEqual(sum(m.type=="note_on" for m in messages),16)
            self.assertTrue(all(m.is_meta or m.type in ("note_on","note_off") for m in messages))
    def test_cancel_releases_notes(self):
        sent=[]
        def send(*args):sent.append(args)
        r=audition.play_events(audition.make_progression(),send,FakeCancel(4))
        self.assertEqual(r,"interrompido")
        self.assertEqual({x[2] for x in sent if x[0]=="note_on"},{x[2] for x in sent if x[0]=="note_off"})
        self.assertTrue(all(x[0] in ("note_on","note_off") for x in sent))
    def test_full_play(self):
        sent=[]
        self.assertEqual(audition.play_events(audition.make_progression(),lambda *x:sent.append(x),FakeCancel()),"concluído")
        self.assertEqual(len(sent),32)
    def test_invalid(self):
        for kwargs in ({"key":"H"},{"bpm":0},{"channels":(1,1)},{"velocity":100},{"channels":(0,)}):
            with self.assertRaises(ValueError):audition.make_progression(**kwargs)
