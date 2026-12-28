import math
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
import wave
from unittest.mock import patch
import audio
import core
import guidance

def fixture(path, signal, seconds=2, rate=44100):
    with wave.open(str(path),"wb") as w:
        w.setparams((1,2,rate,0,"NONE","not compressed"))
        w.writeframes(b"".join(struct.pack("<h",signal(i,rate)) for i in range(int(rate*seconds))))

class GuidanceTests(unittest.TestCase):
    def test_named(self):
        r=guidance.text_report("reference","Nord White Grand")
        self.assertEqual(r["recipe"]["id"],"white")
        self.assertTrue(r["good"] and r["limits"] and r["actions"])
    def test_unknown_reference_not_guessed(self):
        self.assertIsNone(guidance.text_report("reference","Yamaha Xyzzzz")["recipe"])
        self.assertIsNone(guidance.text_report("description","xyzzy")["recipe"])
        self.assertIsNone(guidance.text_report("description","")["recipe"])
    def test_description(self):
        r=guidance.text_report("description","piano worship pad suave")
        self.assertEqual(r["recipe"]["category"],"Worship")
    def test_external(self):
        recipe=dict(core.RECIPES[0],guidance={"strengths":["Tentativa"],"limitations":[42,"Não medido"]})
        r=guidance.external_report(recipe)
        self.assertIn("Tentativa",r["good"])
        self.assertIn("Não medido",r["limits"])
    def test_audio_level_and_recipe(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"good.wav"
            fixture(p,lambda i,r:int(12000*math.sin(i*2*math.pi*440/r)))
            result=guidance.analyze_media(p,description="Nord White Grand")
            self.assertEqual(result["status"],"referencia_utilizavel")
            self.assertEqual(result["recipe"]["id"],"white")
    def test_quiet_clipped_and_silent(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"low.wav"
            fixture(p,lambda i,r:int(150*math.sin(i*2*math.pi*440/r)))
            result=guidance.analyze_media(p,description="piano suave")
            self.assertEqual(result["status"],"revisar_referencia")
            self.assertIsNone(result["recipe"])
            self.assertTrue(any("Sinal baixo" in x for x in result["limits"]))
            fixture(p,lambda i,r:32767 if i%10<5 else -32768)
            result=guidance.analyze_media(p)
            self.assertEqual(result["status"],"revisar_referencia")
            self.assertTrue(any("Saturação" in x for x in result["limits"]))
            fixture(p,lambda i,r:0)
            result=guidance.analyze_media(p)
            self.assertEqual(result["status"],"analise_indisponivel")
            self.assertTrue(any("silencioso" in x for x in result["limits"]))
    def test_invalid_and_segment(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.wav";p.write_text("invalid")
            self.assertEqual(guidance.analyze_media(p)["status"],"analise_indisponivel")
            fixture(p,lambda i,r:int(10000*math.sin(i*2*math.pi*440/r)))
            self.assertEqual(audio.analyze(p,1)["analyzed_seconds"],1)
            self.assertEqual(guidance.analyze_media(p,20)["status"],"analise_indisponivel")
    def test_missing_ffmpeg(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.mp4";p.touch()
            with patch("guidance.shutil.which",return_value=None):
                self.assertIn("FFmpeg não encontrado",guidance.analyze_media(p)["limits"][0])
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg opcional")
    def test_video_extract(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"source.wav";v=Path(d)/"ref.mkv"
            fixture(p,lambda i,r:int(10000*math.sin(i*2*math.pi*440/r)))
            subprocess.run([shutil.which("ffmpeg"),"-nostdin","-loglevel","error","-y","-f","lavfi","-i","color=c=black:s=16x16:r=2:d=2","-i",str(p),"-map","0:v:0","-map","1:a:0","-c:v","ffv1","-c:a","pcm_s16le","-shortest",str(v)],check=True,timeout=20)
            result=guidance.analyze_media(v)
            self.assertEqual(result["status"],"referencia_utilizavel",result)
            self.assertTrue(result["metrics"]["video_extracted"])
            no_audio=Path(d)/"silent.mkv"
            subprocess.run([shutil.which("ffmpeg"),"-nostdin","-loglevel","error","-y","-f","lavfi","-i","color=c=black:s=16x16:r=1:d=1","-an","-c:v","ffv1",str(no_audio)],check=True,timeout=20)
            self.assertEqual(guidance.analyze_media(no_audio)["status"],"analise_indisponivel")
