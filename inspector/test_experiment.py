"""Contract and recorder tests; no Blender dependency."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
import server
from manifest import publish

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from experiment import Recorder


class ExperimentContract(unittest.TestCase):
    def test_tracking_and_discovery(self):
        old=server.BLENDER
        try:
            with tempfile.TemporaryDirectory() as tmp:
                server.BLENDER=Path(tmp).resolve()
                folder=server.BLENDER/'Test';folder.mkdir()
                r=Recorder(folder,['signed'])
                initial=r.score([0],10,{'a':10},'baseline')
                rejected=r.score([.9],4,{'a':4},'line_search',iteration=0)
                r.validation(rejected,[{'id':'crossings','status':'failed'}],'geometry')
                accepted=r.score([.5],6,{'a':6},'accepted_step',iteration=0)
                r.validation(accepted,[{'id':'crossings','status':'passed'}],'geometry')
                actual=r.score([.5],3,{'a':3},'accepted_measurement',source='evaluated_surface')
                self.assertEqual(r.best,rejected)
                self.assertEqual(r.best_feasible,accepted)
                manifest=dict(schema_version=2,name='Test',history_file='history.jsonl',
                    parameters=[dict(id='signed',name='Signed',initial=0,optimized=.5,lower=-1,upper=1)],
                    objective=dict(id='test',direction='minimize'),
                    state_roles=dict(initial='initial',numerical_best='best',accepted_fit='fit'),
                    states=dict(initial=r.state(initial,'Initial'),best=r.state(rejected,'Rejected'),fit=r.state(actual,'Accepted')),
                    default_state='fit',observations=[dict(kind='image_landmark',label='Nose',view='front',target=[1,2],measurements={'initial':[2,2],'fit':[1,2]}),dict(kind='scalar',label='Opening',view='front',target=2,measurements={'fit':2})])
                publish(folder,manifest,artifact_root=server.BLENDER)
                d=server.get_study('Test')
                self.assertEqual(d['default_state'],'fit')
                self.assertEqual(d['history'][0]['value'],6)
                self.assertEqual(len(d['events']),6)
                self.assertEqual(len(d['landmarks']),1)
                self.assertNotIn('best',d['models'])
                self.assertEqual(d['state_roles']['numerical_best'],'best')
                self.assertEqual(server.list_studies()[0]['name'],'Test')
                manifest['state_roles']['bad']='missing'
                with self.assertRaises(ValueError): publish(folder,manifest,artifact_root=server.BLENDER)
                manifest['state_roles'].pop('bad')
                manifest['states']['best']['parameters']={'unknown':0}
                with self.assertRaises(ValueError): publish(folder,manifest,artifact_root=server.BLENDER)
        finally:
            server.BLENDER=old

    def test_no_escaping_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);folder=root/'Blender'/'Run';folder.mkdir(parents=True)
            (root/'secret.png').touch()
            m=dict(schema_version=1,states={'fit':dict(label='Fit',renders={'front':'../../secret.png'})},default_state='fit')
            with self.assertRaises(ValueError): publish(folder,m,artifact_root=folder.parent)

    def test_validation_unknown_and_vector_length(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Recorder(tmp,['p'])
            with self.assertRaises(ValueError): r.vector([])
            row=r.score([0],1,{'a':1},'baseline')
            event=r.validation(row,[{'id':'a','status':'passed'},{'id':'b','status':'not_performed'}],'geometry')
            self.assertIsNone(event['feasible'])
            self.assertIsNone(r.best_feasible)
