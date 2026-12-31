import io, json, itertools
import tempfile
import unittest
import zipfile
from unittest.mock import patch
from pathlib import Path
from PIL import Image
import server
import workflow
from inputs import validate,fields,unpack,TRAITS,traits
from workflow import ROOT,read,write,VIEWS

class TestStudio(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory=Path(tmp.name)
        home=patch.object(server,"HOME",self.directory)
        home.start()
        self.addCleanup(home.stop)

    def test_default_image_fit_and_saved_recipe_routes(self):
        # Exercise the production dispatcher without running Blender or
        # depending on an installed vision environment or local artwork.
        vision=self.directory/".trueform"/"vision-env"
        for relative in ("Scripts/python.exe","bin/python"):
            executable=vision/relative
            executable.parent.mkdir(parents=True)
            executable.touch()
        for saved in (False,True):
            with self.subTest(saved=saved):
                folder=self.directory/("prepared" if saved else "images")
                folder.mkdir()
                if saved:
                    write(folder/"recipe.json",{})
                else:
                    (folder/"silhouettes.npz").touch()
                with patch.object(workflow,"ROOT",self.directory), patch.object(workflow.shutil,"copyfile"), \
                        patch.object(workflow.subprocess,"run") as run:
                    workflow.run(folder,lambda stage: None)
                calls=[call.args[0] for call in run.call_args_list]
                scripts=[Path(cmd[i+1]).name for cmd in calls for i,arg in enumerate(cmd) if arg=="-P"]
                if saved:
                    self.assertIn("assemble.py",scripts)
                    self.assertNotIn("fit_silhouette.py",scripts)
                    self.assertNotIn("finish.py",scripts)
                else:
                    self.assertTrue(any("--relaxed" in cmd for cmd in calls))
                    self.assertIn("fit_segments.py",scripts)
                    self.assertLess(scripts.index("fit_segments.py"),scripts.index("fit_silhouette.py"))
                    self.assertLess(scripts.index("fit_silhouette.py"),scripts.index("finish.py"))
                    for script,scene in [("fit_silhouette.py","Segment fit.blend"),("finish.py","Silhouette fit.blend")]:
                        cmd=next(cmd for cmd in calls if str(workflow.SITE/script) in cmd)
                        self.assertIn(str(folder/scene),cmd)

    def test_empty(self):
        folder=server.create("Other")
        doc=server.describe(folder)
        self.assertEqual(len(doc["missing"]),5)
        self.assertEqual(doc["labels"]["head-back"],[])
        with self.assertRaises(ValueError):
            server.start(folder,doc)

    def test_unknown_file(self):
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,"w") as z:
            z.writestr("../workflow.py","pass")
        with self.assertRaises(ValueError):
            unpack(self.directory,stream.getvalue())

    def test_image_only_readiness_and_optional_rear_head(self):
        folder=server.create()
        for slot in server.ANATOMY:
            Image.new("RGB",(60,100)).save(folder/(slot+".png"))
        with patch.object(server,"vision_ready",return_value=True):
            self.assertEqual(server.describe(folder)["missing"],[])
        with patch.object(server,"vision_ready",return_value=False):
            self.assertEqual(set(server.describe(folder)["missing"]),set(server.ANATOMY))

    def test_detection_keeps_overrides_and_discards_replaced_image_suggestions(self):
        folder=server.create()
        snap=read(folder/"character.json")
        snap["marks"]={"head-right":{"nose tip":[15,22]}}
        out=folder/"snapshot"
        out.mkdir()
        write(out/"character.json",snap)
        write(folder/"character.json",dict(snap,revisions={"head-front":"new"}))
        guesses={"head-front":{"skin sample":[30,40]},"head-right":{"nose tip":[40,50]}}
        report=dict(marks=guesses,contours={})
        write(out/"detection-results.json",report)
        with patch.object(server.subprocess,"run"), patch.object(server,"prepare") as prepare:
            server.detect_inputs(out,folder,list(guesses))
        self.assertEqual(prepare.call_args.args[1]["head-right"]["nose tip"],[15,22])
        self.assertEqual(read(folder/"character.json")["suggestions"],{"head-right":guesses["head-right"]})

    def test_feature_combinations(self):
        folder=server.create("Unrelated character")
        self.assertFalse(any(server.describe(folder)["features"].values()))
        for values in itertools.product((True,False),repeat=len(TRAITS)):
            features=dict(zip(TRAITS,values))
            state=server.change(folder,"edit",json.dumps(dict(features=features)))
            for key in TRAITS:
                for view in ("front","right"):
                    for name in TRAITS[key][view]:
                        self.assertEqual(name in state["labels"]["head-"+view],features[key])
            other=server.create(archive=server.bundle(folder,read(folder/"character.json")))
            self.assertEqual(server.describe(other)["features"],features)
            self.assertEqual(state["labels"]["body-front"],fields("body-front"))
        with self.assertRaises(ValueError):
            traits({"features":{"tusks":"false"}})

    def test_trait_readiness(self):
        folder=server.create("Pilot")
        for k in server.SLOTS:
            Image.new("RGB",(100,120)).save(folder/(k+".png"))
        marks={k:{name:[10,10] for name in fields(k)} for k in server.SLOTS}
        server.change(folder,"edit",json.dumps({"marks":marks}))
        doc=server.change(folder,"edit",json.dumps({"features":{"beard":True}}))
        self.assertEqual(set(doc["missing"]),{"head-front","head-right"})
        for view in ("front","right"):
            marks["head-"+view].update({label:[20,60] for label in TRAITS["beard"][view]})
        self.assertEqual(server.change(folder,"edit",json.dumps({"marks":marks}))["missing"],[])
        off=server.change(folder,"edit",json.dumps({"features":{}}))
        self.assertFalse(off["missing"])
        self.assertIn("beard tip",off["marks"]["head-front"])

    @unittest.skipUnless((ROOT/".trueform/Zoth-Trueblood.zip").exists(),"Local authored refinement pack")
    def test_portable_recipe(self):
        folder=server.create(archive=(ROOT/".trueform/Zoth-Trueblood.zip").read_bytes())
        doc=server.change(folder,"edit",json.dumps({"name":"Anonymous","features":{"ears":True}}))
        self.assertTrue(doc["refined"])
        self.assertFalse(doc["missing"])
        self.assertFalse(doc["demo"])
        self.assertNotIn("beard tip",doc["labels"]["head-front"])
        marks=doc["marks"]
        marks["head-front"]["ear tip · image left"][0]+=1
        self.assertFalse(server.change(folder,"edit",json.dumps({"marks":marks}))["refined"])
        self.assertTrue(server.change(folder,"edit",json.dumps({"use_saved":True}))["refined"])
        with patch.object(server.POOL,"submit"):
            fresh=server.change(folder,"fit",b"{}")
        out=folder/fresh["runs"][0]
        self.assertEqual(read(out/"character.json")["features"],doc["features"])
        self.assertTrue((out/"recipe.json").exists())
        self.assertFalse(list(out.glob("*.blend")))

    def test_original_coordinates(self):
        # All data belongs to a synthetic draft with a different original grid.
        folder=server.create("Draft")
        doc=read(folder/"character.json")
        for k in server.SLOTS:
            if k.startswith("armor"):
                continue
            Image.new("RGB",(384,512),(70,140,100)).save(folder/(k+".png"))
            points={name:[192,50+5*i] for i,name in enumerate(fields(k))}
            if k.startswith("body"):
                points.update(crown=[192,6],floor=[192,496])
                for i,region in enumerate(("shoulders","waist","hips")):
                    points[region+" · left edge"]=[120,105+i*65]
                    points[region+" · right edge"]=[260,105+i*65]
            doc["marks"][k]=points
        write(folder/"character.json",doc)
        self.assertEqual(server.describe(folder)["missing"],[])
        with patch.object(server.POOL,"submit") as submit:
            server.start(folder,doc)
            submit.assert_called_once()
        out=folder/doc["runs"][0]
        self.assertEqual(read(out/"landmarks.json")["views"]["front"]["crown"][:2],[384,12])
        self.assertEqual(read(out/"macro-observations.json")["outline_rows"]["front"][0][1:4],[210,240,520])
        self.assertEqual(read(out/"character.json")["marks"]["body-front"]["crown"],[192,6])
        self.assertFalse(read(out/"status.json")["regional"])
        server.boot()
        self.assertEqual(server.describe(folder)["history"][0]["status"],"Interrupted")
        with self.assertRaises(ValueError):
            validate(folder,{"body-front":{"crown":[389,12]}})

    @unittest.skipUnless((ROOT/"References/Zoth Unarmored Body Study - Front 02.png").exists(),"local art")
    def test_prepared_replay(self):
        folder=server.create("Zoth",demo=True)
        doc=read(folder/"character.json")
        duplicate=server.create(archive=server.bundle(folder,doc))
        state=server.describe(duplicate)
        self.assertFalse(state["demo"])
        self.assertTrue(state["regional"])
        self.assertEqual(state["marks"],doc["marks"])
        self.assertEqual(state["missing"],[])
        with patch.object(server.POOL,"submit"):
            server.change(duplicate,"fit",b"{}")
        out=duplicate/server.describe(duplicate)["runs"][0]
        self.assertTrue((out/"fingers.json").exists())
        server.change(duplicate,"body-right",(folder/"body-right.png").read_bytes())
        self.assertFalse(server.describe(duplicate)["detailed"])
        self.assertTrue((out/"macro-observations.json").exists())

if __name__=="__main__":
    unittest.main()
