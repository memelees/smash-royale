"""Stage upgrades preserve the source import and version intentional geometry."""
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from native_compatibility import sha
from player_stage import visual_bank
from sunshine_crossings import VERSION as CROSSINGS_VERSION
from sunshine_navigation import VERSION as NAVIGATION_VERSION
from sunshine_compile import PRESENTATION_VERSION,COLLISION_VERSION

class StageUpgradeTests(unittest.TestCase):
 def fixture(self,folder):
  installation=Path(folder)/'game-data';original=installation/'sunshine/native-preview';original.mkdir(parents=True)
  for name in ('delfino.dlv','delfino.dlg','delfino.dlc','delfino.dls','delfino.dln'):(original/name).write_bytes(name.encode())
  report=dict(navigation_version=NAVIGATION_VERSION,collision_version=COLLISION_VERSION,ledges=0,navigation={},crossings_version=CROSSINGS_VERSION,files={p.name:sha(p) for p in original.iterdir()})
  (original/'report.json').write_text(json.dumps(report));return installation,original
 def compile(self,cache,melee_files,output,reuse_collision):
  output.mkdir()
  for p in (reuse_collision or cache/'native-preview').iterdir():
   if p.suffix!='.json':(output/p.name).write_bytes(p.read_bytes()+(b'bridge' if reuse_collision is None else b'gold' if p.suffix=='.dlv' else b''))
  (output/'report.json').write_text(json.dumps(dict(navigation_version=NAVIGATION_VERSION,presentation_version=PRESENTATION_VERSION,collision_version=COLLISION_VERSION,crossings_version=CROSSINGS_VERSION,files={p.name:sha(p) for p in output.iterdir()})))
 def test_upgrade_is_private_cached_and_never_changes_source(self):
  with tempfile.TemporaryDirectory() as folder:
   installation,original=self.fixture(folder);before={p.name:p.read_bytes() for p in original.iterdir()}
   with patch('sunshine_compile.compile_scene',side_effect=self.compile) as compile:
    bank=visual_bank(installation);self.assertEqual(visual_bank(installation),bank);self.assertEqual(compile.call_count,1)
   self.assertNotEqual(bank,original);self.assertEqual(before,{p.name:p.read_bytes() for p in original.iterdir()})
   for name in ('delfino.dlc','delfino.dls','delfino.dln'):self.assertEqual((original/name).read_bytes(),(bank/name).read_bytes())
 def test_previous_presentation_gets_the_crate_material_upgrade(self):
  with tempfile.TemporaryDirectory() as folder:
   installation,original=self.fixture(folder)
   report=json.loads((original/'report.json').read_text());report['presentation_version']=2
   (original/'report.json').write_text(json.dumps(report))
   with patch('sunshine_compile.compile_scene',side_effect=self.compile):bank=visual_bank(installation)
   self.assertNotEqual(bank,original)
   self.assertEqual(json.loads((bank/'report.json').read_text())['presentation_version'],PRESENTATION_VERSION)
   self.assertEqual(json.loads((original/'report.json').read_text())['presentation_version'],2)
 def test_crossings_upgrade_rebuilds_physics_and_routes_once_without_touching_import(self):
  with tempfile.TemporaryDirectory() as folder:
   installation,original=self.fixture(folder)
   report=json.loads((original/'report.json').read_text());report.pop('crossings_version')
   (original/'report.json').write_text(json.dumps(report));before={p.name:p.read_bytes() for p in original.iterdir()}
   with patch('sunshine_compile.compile_scene',side_effect=self.compile) as compile:
    bank=visual_bank(installation);self.assertEqual(visual_bank(installation),bank)
    self.assertIsNone(compile.call_args.kwargs['reuse_collision']);self.assertEqual(compile.call_count,1)
   for name in ('delfino.dlv','delfino.dlc','delfino.dls','delfino.dln'):
    self.assertNotEqual((original/name).read_bytes(),(bank/name).read_bytes())
   self.assertEqual(before,{p.name:p.read_bytes() for p in original.iterdir()})
 def test_prop_physics_upgrade_rebuilds_collision_and_routes(self):
  with tempfile.TemporaryDirectory() as folder:
   installation,original=self.fixture(folder)
   report=json.loads((original/'report.json').read_text());report.pop('collision_version')
   (original/'report.json').write_text(json.dumps(report))
   with patch('sunshine_compile.compile_scene',side_effect=self.compile) as compile:
    bank=visual_bank(installation);self.assertEqual(visual_bank(installation),bank)
    self.assertIsNone(compile.call_args.kwargs['reuse_collision']);self.assertEqual(compile.call_count,1)
   self.assertNotEqual((original/'delfino.dlc').read_bytes(),(bank/'delfino.dlc').read_bytes())
 def test_unexpected_collision_change_never_gets_installed(self):
  with tempfile.TemporaryDirectory() as folder:
   installation,original=self.fixture(folder)
   def bad(*args,**kwargs):
    self.compile(*args,**kwargs);(kwargs['output']/'delfino.dlc').write_bytes(b'unexpected change')
   with patch('sunshine_compile.compile_scene',side_effect=bad):
    with self.assertRaises(ValueError):visual_bank(installation)
   self.assertEqual((original/'delfino.dlc').read_bytes(),b'delfino.dlc')
   self.assertFalse(any(p.name[0]!='.' for p in (installation.parent/'stage-cache').iterdir()))

 def test_navigation_upgrade_preserves_collision_and_caches_once(self):
  with tempfile.TemporaryDirectory() as folder:
   installation,original=self.fixture(folder)
   report=json.loads((original/'report.json').read_text());report['navigation_version']=1
   (original/'report.json').write_text(json.dumps(report));before={p.name:p.read_bytes() for p in original.iterdir()}
   def navigation(*args,**kwargs):
    self.compile(*args,**kwargs);output=kwargs['output'];(output/'delfino.dln').write_bytes(b'new routes')
    current=json.loads((output/'report.json').read_text());current['files']['delfino.dln']=sha(output/'delfino.dln')
    (output/'report.json').write_text(json.dumps(current))
   with patch('sunshine_compile.compile_scene',side_effect=navigation) as compile:
    bank=visual_bank(installation);self.assertEqual(visual_bank(installation),bank);self.assertEqual(compile.call_count,1)
    self.assertEqual(compile.call_args.kwargs['reuse_collision'],original)
   for name in ('delfino.dlc','delfino.dls'):self.assertEqual((original/name).read_bytes(),(bank/name).read_bytes())
   self.assertEqual((bank/'delfino.dln').read_bytes(),b'new routes')
   self.assertEqual(before,{p.name:p.read_bytes() for p in original.iterdir()})

if __name__=='__main__':unittest.main()
