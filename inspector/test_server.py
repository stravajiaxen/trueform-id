import unittest, tempfile, json, struct
from pathlib import Path
from urllib.parse import unquote
import server
from manifest import publish

class ExistingStudies(unittest.TestCase):
    def test_published_head_reviews(self):
        for number in range(1,8):
            folder, = (p for p in server.BLENDER.glob(f"Head Review {number:02d} - *") if p.is_dir())
            study=server.get_study(folder.name)
            for view in server.VIEWS:
                self.assertEqual(self.png_dimensions(study["references"][view]),(501,585))
                self.assertTrue(any(s["images"].get(view) for s in study["states"].values()))

    @unittest.skipUnless(any(server.BLENDER.glob("*/*.blend")), "Requires local Blender scenes")
    def test_actual_studies(self):
        studies=server.list_studies()
        self.assertGreaterEqual(len(studies),10)
        for name in server.LEGACY:
            with self.subTest(name=name):
                d=server.get_study(name)
                self.assertTrue(d["models"]["fit"])
                self.assertTrue(d["parameters"])
                self.assertTrue(d["metrics"])
                for url in d["references"].values():
                    self.assertEqual(self.png_dimensions(url),(501,585))
                for url in d["states"]["fit"]["images"].values():
                    self.assertEqual(self.png_dimensions(url),(1002,1170))
    def png_dimensions(self,url):
        p=server.BLENDER/unquote(url.split("/artifact/")[1])
        with p.open("rb") as f:return struct.unpack(">II",f.read(24)[16:24])
    @unittest.skipUnless(any(server.BLENDER.glob("*/*.blend")), "Requires local Blender scenes")
    def test_state_semantics(self):
        tusk=server.get_study("Tusk Study")
        self.assertNotEqual(tusk["models"]["fit"],tusk["models"]["final"])
        self.assertNotEqual(tusk["states"]["fit"]["images"],tusk["states"]["final"]["images"])
        self.assertIn("previous",server.get_study("Native Fit")["states"])
        extended=server.get_study("Extended Wrap Fit")
        self.assertEqual(next(p["upper"] for p in extended["parameters"] if p["name"]=="Mouth_corner_wrap"),2)
        self.assertTrue(any(m.get("derived") for m in extended["metrics"]))
    def test_paths(self):
        with self.assertRaises(ValueError):server.safe(server.BLENDER/".."/"README.md")
    def test_mesh_cache_if_present(self):
        for p in server.CACHE.glob("*/mesh.json"):
            d=json.loads(p.read_text())
            self.assertGreater(d["vertices"],0)
            self.assertEqual((p.parent/"mesh.bin").stat().st_size,d["vertices"]*48)

class ManifestCompatibility(unittest.TestCase):
    def test_body_manifest_stage_metadata(self):
        old=server.BLENDER
        try:
            with tempfile.TemporaryDirectory() as t:
                server.BLENDER=Path(t).resolve()
                folder=server.BLENDER/"Body";folder.mkdir()
                for filename in ("front.png","right.png","back.png","final.blend","details.json","review.jpg"):
                    (folder/filename).touch()
                manifest={
                    "schema_version":1,"scope":"body","landmark_grid":[768,1024],
                    "references":{view:view+".png" for view in ("front","right","back")},
                    "model_cameras":{"front":"Front · camera 2"},
                    "states":{"final":{"label":"Joint body fit","blend":"final.blend"}},
                    "default_state":"final","notes":["Fixed cameras"],
                    "diagnostics":{"Outline review":"review.jpg"},"raw_result":"details.json",
                }
                publish(folder,manifest)
                study=server.get_study("Body")
                self.assertEqual(study["scope"],"body")
                self.assertEqual(server.list_studies()[0]["scope"],"body")
                self.assertEqual(study["grid"],[768,1024])
                self.assertEqual(study["views"],["front","right","back"])
                self.assertEqual(study["model_cameras"]["front"],"Front · camera 2")
                self.assertEqual(study["notes"],["Fixed cameras"])
                self.assertEqual(study["raw_url"],"/artifact/Body/details.json")
                self.assertEqual(study["diagnostics"],[{"name":"Outline review","url":"/artifact/Body/review.jpg"}])
                self.assertIn("final",study["models"])
        finally:server.BLENDER=old

    def test_new_and_malformed(self):
        old=server.BLENDER
        try:
            with tempfile.TemporaryDirectory() as t:
                server.BLENDER=Path(t).resolve()
                folder=server.BLENDER/"Future";folder.mkdir()
                result=folder/"results.json";result.write_text('{"sliders":{"x":[0,1]}}')
                manifest={"schema_version":1,"name":"Future run","states":{"best":{"label":"Best feasible","renders":{}}},"default_state":"best","status":"In progress"}
                publish(folder,manifest)
                self.assertEqual(result.read_text(),'{"sliders":{"x":[0,1]}}')
                self.assertEqual(server.get_study("Future")["default_state"],"best")
                bad=server.BLENDER/"Malformed";bad.mkdir();(bad/"results.json").write_text("{")
                self.assertEqual(next(d["status"] for d in server.list_studies() if d["id"]=="Malformed"),"Unreadable")
        finally:server.BLENDER=old

if __name__=="__main__":unittest.main()
