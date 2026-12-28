import json, math, tempfile, unittest, wave, struct
from pathlib import Path
import core, roland, audio
class CatalogTests(unittest.TestCase):
 def test_all_recipes(self):
  self.assertEqual(len({r["id"] for r in core.RECIPES}),len(core.RECIPES))
  self.assertGreaterEqual(len(core.RECIPES),30)
  for r in core.RECIPES:
   core.validate(r)
   p=core.plan(r)
   self.assertTrue(all(x["program_display"]==x["program_midi"]+1 for x in p))
 def test_search(self):
  self.assertEqual(core.recommend("Nord White Grand")[0]["id"],"white")
  self.assertEqual(core.recommend("Yamaha CFX")[0]["id"],"cfx")
  self.assertEqual(core.recommend("worship piano pad")[0]["category"],"Worship")
 def test_offsets(self):
  r=core.adapt(core.RECIPES[0],"mais escuro e seco")
  self.assertEqual(r["layers"][0]["cutoff"],3)
  self.assertEqual(r["layers"][0]["reverb"],15)
  a=core.simulated_changes(r)[0]["changes"]
  self.assertEqual(next(x["value"] for x in a if x["parameter"]=="cutoff"),67)
 def test_reject(self):
  for l in [{"base":"evil"},dict(core.RECIPES[0]["layers"][0],cutoff=99),dict(core.RECIPES[0]["layers"][0],level=True),dict(core.RECIPES[0]["layers"][0],sysex="F0")]:
   with self.assertRaises(ValueError): core.validate({"name":"test","layers":[l]})
 def test_export(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"recipe.json";core.export(core.RECIPES[0],p)
   self.assertEqual(json.loads(p.read_text())["status"],"illustrative_not_hardware_tested")
class MidiTests(unittest.TestCase):
 def test_request(self):
  self.assertEqual(roland.rq1(1),tuple(bytes.fromhex("F0 41 10 00 00 77 11 18 00 20 00 00 00 00 4C 7C F7")))
  self.assertEqual(roland.address(16),(24,0,47,0))
  with self.assertRaises(ValueError):roland.rq1(17)
  with self.assertRaises(ValueError):roland.rq1(1,127)
 def test_decode(self):
  self.assertEqual(roland.mock(2)["channel"],2)
  b=[0]*76; b[9]=85; body=roland.address(1)+tuple(b)
  packet=(240,65,16,0,0,119,18,*body,roland.checksum(body),247)
  self.assertEqual(roland.decode(packet,1)["level"],85)
  for pkt,part in [(packet,2),(packet[:-2]+((packet[-2]+1)%128,247),1),(packet[:-1],1),((240,65,16,0,0,118,*packet[6:]),1)]:
   with self.assertRaises(ValueError):roland.decode(pkt,part)
class AudioTests(unittest.TestCase):
 def test_metrics(self):
  with tempfile.TemporaryDirectory() as d:
   a=Path(d)/"a.wav"; b=Path(d)/"b.wav"
   for p,f in [(a,220),(b,880)]:
    with wave.open(str(p),"wb") as w:
     w.setparams((1,2,44100,0,"NONE","not compressed"));w.writeframes(struct.pack("<"+"h"*44100,*[int(8000*math.sin(2*math.pi*f*i/44100)) for i in range(44100)]))
   x,y=audio.analyze(a),audio.analyze(b)
   self.assertGreater(y["brightness_proxy"],x["brightness_proxy"])
   self.assertEqual(audio.compare(x,x)["rms_dbfs"],0)
   self.assertGreater(audio.compare(x,y)["brightness_proxy"],0)
if __name__=="__main__":unittest.main()
