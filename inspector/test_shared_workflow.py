"""Tests for the shared adapters; no Blender install required."""
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from parameters import ShapeKeyBindings, column_definitions
from observations import (point_observation, contour_observation, overlay_record,
                          residual, region_view_components, validate_weights)
from experiment import Recorder


class SharedWorkflow(unittest.TestCase):
    def test_linked_and_signed_round_trip(self):
        blocks={n:SimpleNamespace(name=n,value=0) for n in ('left','right','negative','positive')}
        p=[dict(id='linked',lower=0,upper=2,bindings=dict(positive=['left','right'],negative=[])),
           dict(id='signed',lower=-1,upper=1,bindings=dict(positive=['positive'],negative=['negative']))]
        b=ShapeKeyBindings(p,blocks)
        b.apply([1.5,-.4]);self.assertEqual(b.read(),{'linked':1.5,'signed':-.4})
        b.apply([.1,.8]);self.assertEqual(blocks['negative'].value,0)
        b.verify({'linked':.1,'signed':.8})
        blocks['negative'].value=.1
        with self.assertRaises(ValueError):b.read()
        blocks['negative'].value=0;blocks['right'].value=.2
        with self.assertRaises(ValueError):b.read()
        with self.assertRaises(ValueError):b.apply([3,0])
        self.assertEqual(blocks['right'].value,.2)
        with self.assertRaises(ValueError):b.verify({'linked':.1,'signed':.8})
        with self.assertRaises(ValueError):ShapeKeyBindings(p+[p[0]])
    def test_column_adapter(self):
        blocks=[SimpleNamespace(name=n) for n in ('neg','direct','pos')]
        definitions,read=column_definitions(blocks,[(0,2)],[1,2,1],[.4,.5,0],[0,.2,.1])
        self.assertEqual([p['id'] for p in definitions],['direct','pos / neg'])
        self.assertEqual(read([.4,.5,0]),[.5,-.4])
        self.assertEqual(ShapeKeyBindings(definitions).expand(read([.4,.5,0])),{'direct':.5,'neg':.4,'pos':0})
    def test_observations(self):
        p=point_observation('a','lid','front','lid',1,[1,2],1,{'initial':[3,2]})
        c=contour_observation('b','lid','front','rim',1,4,3,{'initial':5},axis='y')
        h=contour_observation('h','lid','side','rim',7,4,0,{'initial':100},axis='x')
        self.assertEqual(overlay_record(c)['initial'],[1,5])
        self.assertEqual(overlay_record(h)['target'],[4,7])
        self.assertEqual(residual([1,2],[3,2]),(2,0))
        with self.assertRaises(ValueError):residual(1,[1,2])
        policy={'camera_weights':{'front':1,'side':0},'region_weights':{'lid':1},'regularization':0}
        validate_weights(policy)
        self.assertEqual(region_view_components([p,c,h],{'a':[3,2],'b':5,'h':100},policy),{'lid':1.75})
    def test_evaluated_recorder(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Recorder(tmp,['x'],comparison_source='evaluated_surface')
            a=r.score([0],5,{},'initial',source='evaluated_surface')
            r.validation(a,[{'id':'geometry','status':'passed'}],'check')
            b=r.score([.5],2,{},'candidate',source='evaluated_surface')
            r.validation(b,[{'id':'geometry','status':'failed'}],'check')
            r.score([.9],1,{},'prediction',source='predicted_surface')
            self.assertEqual(r.best,b);self.assertEqual(r.best_feasible,a)
