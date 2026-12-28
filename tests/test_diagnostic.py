import copy,json,tempfile,unittest
from pathlib import Path
import diagnostic as d, integration as bridge, roland, core

def frame(block,device=16,data=None,offset=0):
    if data is None:data=bytes(block.size)
    address=d.packed(d.number(block.address)+offset)
    body=address+tuple(data)
    return (240,65,device,*roland.MODEL,18,*body,roland.checksum(body),247)

class DiagnosticTests(unittest.TestCase):
    def test_identity_strict(self):
        p=bytes.fromhex("F0 7E 10 06 02 41 77 02 00 00 00 00 01 00 F7")
        self.assertEqual(d.identity(p)["model"],"FA-06")
        for i in (1,3,5,6,7,8,10,11,13,14):
            q=bytearray(p);q[i]=127
            with self.assertRaises(ValueError):d.identity(q)
        for code,name in [(1,"FA-08"),(2,"FA-07")]:
            q=bytearray(p);q[10]=code;self.assertEqual(d.identity(q)["model"],name)
    def test_address_and_sizes(self):
        self.assertEqual(d.block("sna",1).address,(25,2,0,0))
        self.assertEqual(d.block("sna",16).address,(28,98,0,0))
        self.assertEqual(d.block("sna_mfx",16).address,(28,98,2,0))
        self.assertEqual(d.block("zone",16).address,(24,0,79,0))
        self.assertEqual(d.block("sna_mfx",1).size,145)
        for k in ("part","zone","eq","sna","sna_mfx"):
            q=d.request(k,1,16);self.assertEqual(q[6],17)
        with self.assertRaises(ValueError):d.block("system",1)
    def test_fragment_validation(self):
        b=d.block("sna_mfx",1); x=bytes(i%128 for i in range(b.size))
        f1=frame(b,data=x[:80]); f2=frame(b,data=x[80:],offset=80)
        self.assertEqual(d.collect([f2,f1,f1],b,16),x)
        with self.assertRaises(ValueError):d.collect([f1],b,16)
        with self.assertRaises(ValueError):d.collect([f1,frame(b,data=bytes([1]),offset=0),f2],b,16)
        corrupt=list(f2);corrupt[-2]=(corrupt[-2]+1)%128
        with self.assertRaises(ValueError):d.collect([f1,corrupt],b,16)
        with self.assertRaises(ValueError):d.decode_fragment(frame(b,device=17),b,16)
    def test_sna_and_scope(self):
        result=d.mock_snapshot();self.assertEqual(len(result["parts"]),16)
        grand=result["parts"][0]
        self.assertEqual(grand["engine"],"SN-A")
        self.assertEqual(grand["sna"]["name"],"Mock Grand")
        with self.assertRaises(ValueError):d.piano_fields(grand["sna"])
        piano=d.piano_fields(grand["sna"],True);self.assertEqual(piano["tone_character"],0)
        self.assertEqual(piano["stereo_width"],63)
        self.assertNotIn("sna",result["parts"][1])
    def test_save_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"result.json";d.save_snapshot(d.mock_snapshot([1]),p)
            with self.assertRaises(FileExistsError):d.save_snapshot({},p)
    def test_ports(self):
        self.assertFalse(d.port_allowed("FA-06 DAW CTRL"))
        self.assertFalse(d.port_allowed("MIDIOUT2 (FA-06)"))
        self.assertTrue(d.port_allowed("FA-06"))
    def test_diff(self):
        snapshot=d.mock_snapshot([1,2]); before=copy.deepcopy(snapshot)
        target=copy.deepcopy(core.RECIPES[0])
        plan=bridge.diff_recipe(target,snapshot)
        self.assertEqual(plan["status"],"preview_only");self.assertEqual(snapshot,before)
        self.assertEqual(plan["changes"][0]["base_matches"],True)
        snapshot["parts"][0]["bank_msb"]=87
        self.assertFalse(bridge.diff_recipe(target,snapshot)["changes"][0]["base_matches"])
    def test_editor_summary(self):
        p={"bankMsb":89,"bankLsb":64,"program":0,"level":100,"chorusSend":0,"reverbSend":25,"keyboardSwitch":True}
        doc={"studioSet":{"parts":[dict(p) for _ in range(16)]},"toneBlobs":{"untouched":"fictional"}}
        saved=copy.deepcopy(doc);out=bridge.faeditor_summary(doc)
        self.assertEqual(out["parts"][0]["program_display"],1);self.assertEqual(doc,saved)
        doc["studioSet"]["parts"][0]["level"]=True
        with self.assertRaises(ValueError):bridge.faeditor_summary(doc)
    def test_read_session_fake_io(self):
        class Msg:
            type="sysex"
            def __init__(self,raw):self.raw=raw
            def bytes(self):return self.raw
        class In:
            def __init__(self):self.pending=[]
            def iter_pending(self):
                x=self.pending;self.pending=[];return iter(x)
        i=In()
        class Out:
            def __init__(self):self.sent=[]
            def send(self,m):
                self.sent.append(m)
                if m==d.IDENTITY_REQUEST:i.pending.append(Msg(bytes.fromhex("F0 7E 10 06 02 41 77 02 00 00 00 00 01 00 F7")))
                else:
                    assert m[6]==17
                    for k in ("part","zone","eq","sna","sna_mfx"):
                        if m==d.request(k,1,16):i.pending.append(Msg(frame(d.block(k,1),data=d.FakeFA().read(k,1))))
        o=Out();s=d.ReadSession(i,o,lambda typ,data:(240,*data,247),timeout=.1)
        with self.assertRaises(RuntimeError):s.read("part",1)
        snapshot=d.snapshot_session(s,[1]);self.assertEqual(len(o.sent),6);self.assertEqual(snapshot["parts"][0]["sna"]["name"],"Mock Grand")
        self.assertTrue(all(m==d.IDENTITY_REQUEST or m[6]==17 for m in o.sent))

if __name__=="__main__":unittest.main()
