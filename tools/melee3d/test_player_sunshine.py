from pathlib import Path
import os, shutil, struct, subprocess, tempfile, unittest
from unittest.mock import patch
from native_compatibility import ROOT
from player_sunshine import MAPS,FILES,GATES,register,verify,configure,convert_map,bank_identity,promote

def fixture(directory,marker=b'private-fixture'):
 directory.mkdir()
 for name in FILES:(directory/name).write_bytes(name[-3:].upper().encode()+b'1'+b'\0'*8+marker)
 (directory/'delfino.dlc').write_bytes(struct.pack('<4s2I',b'DLC1',1,1)+b'\0'*56)
 (directory/'delfino.dln').write_bytes(struct.pack('<4s3If',b'DLN1',3,32,0,16)+b'\0'*(32*24))

class SunshineRegistryTests(unittest.TestCase):
 def test_only_the_three_added_sunshine_worlds_can_be_registered(self):
  self.assertEqual(tuple(MAPS),('bianco','sirena','pianta'))
  with tempfile.TemporaryDirectory()as td:
   with self.assertRaisesRegex(ValueError,'Unsupported'):register(Path(td)/'game-data','ricco',Path(td))
 def test_unaccepted_survey_never_becomes_a_normal_menu_choice(self):
  with tempfile.TemporaryDirectory()as td:
   root=Path(td);source=root/'survey';fixture(source);installation=root/'game-data'
   bank=register(installation,'bianco',source);self.assertEqual(verify(bank,'bianco',playable=False)['status'],'playtest')
   with patch('player_pictures.picture',side_effect=AssertionError('hidden candidate must not load art')):
    env={};configure(installation,{},root,env);self.assertEqual(env,{})
   with patch('player_pictures.picture',return_value=root/'saved.b3t'):
    configure(installation,{},root,env,playtest=True)
   self.assertEqual(env['MELEE3D_NATIVE_BIANCO'],str(bank.resolve()));self.assertNotIn('MELEE3D_NATIVE_SIRENA',env)
 def test_native_acceptance_mounts_saved_bank_and_photo_without_processes(self):
  with tempfile.TemporaryDirectory()as td,patch('subprocess.run',side_effect=AssertionError('launch must not author previews')):
   root=Path(td);source=root/'survey';fixture(source);installation=root/'game-data'
   bank=register(installation,'sirena',source,{g:True for g in GATES});env={};configure(installation,{},root,env)
   self.assertEqual(env['MELEE3D_NATIVE_SIRENA'],str(bank.resolve()));self.assertTrue(Path(env['MELEE3D_NATIVE_SIRENA_PREVIEW']).is_file())
 def test_only_completed_acceptance_can_promote_the_exact_registered_revision(self):
  with tempfile.TemporaryDirectory()as td:
   root=Path(td);source=root/'survey';fixture(source);installation=root/'game-data';bank=register(installation,'bianco',source)
   contract={'files':bank_identity(source),'acceptance':{g:g!='routes'for g in GATES}}
   with self.assertRaisesRegex(ValueError,'completed native acceptance'):promote(installation,'bianco',contract)
   self.assertEqual(verify(bank,'bianco',playable=False)['status'],'playtest')
   contract['acceptance']['routes']=True;promote(installation,'bianco',contract)
   self.assertEqual(verify(bank,'bianco')['status'],'playable')
 def test_changed_bank_fails_before_mount_and_symlink_is_not_accepted(self):
  with tempfile.TemporaryDirectory()as td:
   root=Path(td);source=root/'survey';fixture(source);installation=root/'game-data'
   bank=register(installation,'pianta',source,{g:True for g in GATES});(bank/'delfino.dlv').write_bytes(b'changed')
   with self.assertRaisesRegex(ValueError,'Invalid Sunshine bank'):configure(installation,{},root,{})
   (bank/'delfino.dlv').unlink();(bank/'delfino.dlv').symlink_to(source/'delfino.dlv')
   with self.assertRaisesRegex(ValueError,'regular file'):verify(bank,'pianta')
 @unittest.skipUnless(shutil.which('cc'), 'a C compiler is required')
 def test_native_selection_skips_all_missing_combinations_in_both_directions(self):
  code='''#include "m3d_stage_choices.h"
#include <assert.h>
int main(){for(int i=0;i<6;i++)assert(m3d_stage_sunshine_kill_depth(i)==(i==5?220.f:85.f));int order[]={0,3,4,5,1,2};for(unsigned mask=1;mask<64;mask+=2)for(int p=0;p<6;p++)for(int dir=-1;dir<=1;dir+=2){int expected=p;for(int n=0;n<6;n++){expected=(expected+(dir>0?1:5))%6;if(mask&(1u<<order[expected]))break;}assert(m3d_stage_choice_next_mask(order[p],dir,mask)==order[expected]);}assert(m3d_stage_choice_id(1)==9);assert(m3d_stage_choice_id(2)==4);assert(m3d_stage_choice_id(3)==32);assert(m3d_stage_choice_id(4)==32);assert(m3d_stage_choice_id(5)==32);}'''
  with tempfile.TemporaryDirectory()as td:
   source=Path(td)/'check.c';source.write_text(code);binary=Path(td)/'check'
   # GitHub's Windows machines have MinGW, whose compiler comes without the memory checkers.
   checkers=[] if os.name=='nt' else ['-fsanitize=address,undefined']
   subprocess.run(['cc',*checkers,'-I'+str(ROOT/'native/mac'),str(source),'-o',str(binary)],check=True);subprocess.run([str(binary)],check=True)
 def test_fresh_import_maps_survive_atomic_install_rename_and_use_saved_photos(self):
  with tempfile.TemporaryDirectory()as td:
   root=Path(td);stage=root/'staged';(stage/'sunshine').mkdir(parents=True);contracts={}
   for key in MAPS:
    source=root/key;fixture(source,key.encode());contracts[key]={'files':bank_identity(source),'acceptance':{g:True for g in GATES}}
   def compiler(key):
    return lambda source,target,scale:fixture(target,key.encode())
   with patch('sunshine_scale.measure',return_value={'scale':.08}),patch('sunshine_bianco_playable.convert',side_effect=compiler('bianco')),patch('sunshine_sirena_prototype.convert_candidate',side_effect=compiler('sirena')),patch('sunshine_pianta_prototype.convert',side_effect=compiler('pianta')):
    for key in MAPS:convert_map(stage,stage/'sunshine',key,contracts[key])
   final=root/'game-data';stage.rename(final)
   with patch('subprocess.run',side_effect=AssertionError('normal launch must only load saved images')):
    env={};configure(final,{},root,env)
   for key,(_,variable)in MAPS.items():
    self.assertEqual(Path(env[variable]),(final/'sunshine/maps'/key).resolve())
    self.assertTrue(Path(env[variable+'_PREVIEW']).is_file())
 def test_setup_rejects_an_unreviewed_compiler_output_before_exposing_map(self):
  with tempfile.TemporaryDirectory()as td:
   root=Path(td);stage=root/'stage';(stage/'sunshine').mkdir(parents=True);source=root/'reference';fixture(source)
   contracts={key:{'files':bank_identity(source),'acceptance':{g:True for g in GATES}}for key in MAPS}
   with patch('sunshine_scale.measure',return_value={'scale':.08}),patch('sunshine_bianco_playable.convert',side_effect=lambda source,target,scale:fixture(target,b'changed')):
    with self.assertRaisesRegex(ValueError,'differs from the reviewed'):convert_map(stage,stage/'sunshine','bianco',contracts['bianco'])
   self.assertFalse((stage/'sunshine/maps/bianco/map.json').exists())
 def test_converter_hashes_shipped_sources_when_module_file_is_virtual_pyz(self):
  import hashlib,shutil,sys
  import sunshine_bianco_playable as bianco
  with tempfile.TemporaryDirectory()as td:
   root=Path(td);bundle=root/'app';shipped=bundle/'payload/tools/melee3d';shipped.mkdir(parents=True)
   original=ROOT/'tools/melee3d/sunshine_bianco_playable.py';shutil.copy2(original,shipped/original.name)
   donor=root/'donor'
   for name in ('map/scene.bin','map/map.col','map/map/map.bmd'):
    p=donor/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(name.encode())
   output=root/'private/bank'
   def fake_curate(source,target):Path(target).mkdir();return {'files':{}}
   with patch.object(sys,'frozen',True,create=True),patch.object(sys,'_MEIPASS',str(bundle),create=True),patch.object(bianco,'__file__','/virtual/PYZ/sunshine_bianco_playable.py'),patch.object(bianco,'collect',return_value=([],[],[],[],{'failed_models':[]})),patch.object(bianco,'write_banks'),patch.object(bianco,'curate',side_effect=fake_curate):
    result=bianco.convert(donor,output,.08)
   self.assertEqual(result['converter_sha256'],hashlib.sha256(original.read_bytes()).hexdigest())

if __name__=='__main__':unittest.main()
