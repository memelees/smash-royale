"""Regression checks for source-authored Sunshine shared prop bindings."""
import struct
from pathlib import Path
import unittest
from unittest.mock import patch

from sunshine_scene import chunks,static_model
from sunshine_compile import materials,prop_model_candidates
from sunshine_survey_brg import DEFAULT, bianco_texture_table, survey_material_chunks, source_shadow_policy,source_column_detail,timber_column_triangle


def synthetic_table():
    # Synthetic CMPR blocks contain no donor image. Both ResTIMGS share them.
    tex=bytearray(32+64+32768+64)
    struct.pack_into('>4sIHHII',tex,0,b'TEX1',len(tex),2,65535,32,32+64+32768)
    for i in range(2):
        o=32+i*32;struct.pack_into('>2B2H2B',tex,o,14,0,256,256,1,1)
        struct.pack_into('>I',tex,o+28,96-o)
    o=32+64+32768;struct.pack_into('>HH',tex,o,2,65535)
    for i in range(2):struct.pack_into('>HH',tex,o+4+i*4,0,12)
    name=b'J_bianco_obj\0';tex[o+12:o+12+len(name)]=name
    result=bytearray(32)+tex
    struct.pack_into('>8sII',result,0,b'J3D2bmt3',len(result),2)
    return bytes(result)


class BiancoBindingTests(unittest.TestCase):
    def test_known_texture_only_count_quirk_and_bounds(self):
        data=synthetic_table();self.assertEqual(bianco_texture_table(data),data[32:])
        for broken in (data[:-1],data+b'\0',data[:32]+b'MAT3'+data[36:]):
            with self.assertRaises(ValueError):bianco_texture_table(broken)
        broken=bytearray(data);struct.pack_into('>I',broken,32+32+28,len(data))
        with self.assertRaises(ValueError):bianco_texture_table(bytes(broken))

    def test_exact_scope_other_world_and_other_actor_unchanged(self):
        base={'MAT3':b'original','TEX1':b'placeholder'}
        with patch('sunshine_survey_brg.material_chunks',return_value=(base,None)),patch('sunshine_survey_brg.bianco_texture_table') as override:
            self.assertIs(survey_material_chunks(Path('/private/ricco0'),Path('lamp.bmd'),base,'MapObjGeneral','lampBianco')[0],base)
            self.assertIs(survey_material_chunks(Path('/private/bianco0'),Path('palm.bmd'),base,'Palm','palmNormal')[0],base)
            self.assertIs(survey_material_chunks(Path('/private/bianco0'),Path('lamp.bmd'),base,'NPC','lampBianco')[0],base)
            override.assert_not_called()

    @unittest.skipUnless((DEFAULT/'archives/bianco0/mapobj/bianco.bmt').exists(),'Private donor cache unavailable')
    def test_actual_lamp_and_mini_windmill_binding_retains_mat3(self):
        directory=DEFAULT/'archives/bianco0'
        for klass,name in [('MapObjGeneral','lampbianco'),('MiniWindmill','miniwindmilll')]:
            path=directory/'mapobj'/f'{name}.bmd';base=chunks(path.read_bytes())
            before=materials(base);after,source=survey_material_chunks(directory,path,base,klass,name)
            self.assertEqual(after['MAT3'],base['MAT3'])
            self.assertTrue(all(m['texture']['width']==8 for m in before))
            bound=materials(after)
            self.assertTrue(all((m['texture']['name'],m['texture']['format'],m['texture']['width'],m['texture']['height'])==('J_bianco_obj',14,256,256)for m in bound))
            self.assertEqual([m['state']for m in before],[m['state']for m in bound])
            self.assertEqual(source.name,'bianco.bmt')

    @unittest.skipUnless((DEFAULT/'archives/bianco0/mapobj/arrowboard.bmt').exists(),'Private donor cache unavailable')
    def test_original_left_right_up_and_down_sign_materials(self):
        directory=DEFAULT/'archives/bianco0'
        for name in ('arrowboardlr','arrowboardup','arrowboarddown'):
            path=directory/'mapobj'/f'{name}.bmd'
            # Down is shipped even though the representative scene uses LR/Up.
            base=chunks(path.read_bytes());before=materials(base)
            self.assertEqual(before[0]['texture']['name'],'K_name_dummy')
            after,source=survey_material_chunks(directory,path,base,'MapObjBase',name)
            bound=materials(after)
            self.assertEqual((bound[0]['texture']['name'],bound[0]['texture']['width'],bound[0]['texture']['height']),('K_yajirushiBoard',64,32))
            self.assertNotEqual(bound[0]['texture']['data'],before[0]['texture']['data'])
            self.assertEqual(source.name,'arrowboard.bmt')
            # Unlisted actor classes must never get a guessed shared table.
            untouched,_=survey_material_chunks(directory,path,base,'NPC',name)
            self.assertEqual(untouched,base)

    @unittest.skipUnless((DEFAULT/'archives/mamma7/mapobj/mirror.bmt').exists(),'Private donor cache unavailable')
    def test_gelato_source_listed_sand_and_mirror_texture_tables(self):
        directory=DEFAULT/'archives/mamma7'
        for klass,name,expected in [('SandBombBase','sandbombbasefoot','suna'),('SandBombBase','sandbombbasepyramid','suna'),('LeanMirror','mirrors','J_MirrorSide'),('LeanMirror','mirrorl','J_MirrorSide')]:
            path=directory/'mapobj'/f'{name}.bmd';base=chunks(path.read_bytes())
            after,_=survey_material_chunks(directory,path,base,klass,name)
            self.assertEqual(after['MAT3'],base['MAT3'])
            self.assertIn(expected,[m['texture']['name']for m in materials(after)])
            untouched,_=survey_material_chunks(DEFAULT/'archives/ricco6',path,base,klass,name)
            self.assertEqual(untouched,base)

    @unittest.skipUnless((DEFAULT/'archives/ricco6/mapobj/kibako.bmt').exists(),'Private donor cache unavailable')
    def test_ricco_woodbox_uses_original_named_alias_and_table(self):
        directory=DEFAULT/'archives/ricco6';obj=dict(klass='WoodBox',model='WoodBox')
        choices=prop_model_candidates(obj)
        self.assertIn('mapobj/kibako.bmd',choices)
        path=next(directory/name for name in choices if (directory/name).exists())
        cs,table=survey_material_chunks(directory,path,chunks(path.read_bytes()),'WoodBox','WoodBox')
        self.assertEqual(table.name,'kibako.bmt')
        self.assertFalse(any('dummy' in m['texture']['name'].lower()for m in materials(cs)))

    @unittest.skipUnless((DEFAULT/'archives/bianco0/map/map/map.bmd').exists(),'Private donor cache unavailable')
    def test_actual_shadow_mask_pixels_and_receiver_geometry_preserved(self):
        cs=chunks((DEFAULT/'archives/bianco0/map/map/map.bmd').read_bytes());before=materials(cs);after=materials(cs)
        matched=source_shadow_policy(cs,after)
        self.assertEqual(matched,['_kage_02_Wall','_kage_02_Wall(2)'])
        for original,adapted in zip(before,after):
            self.assertEqual(original['rgba'],adapted['rgba'])
            if adapted.get('shadow_alpha_mask'):
                self.assertEqual(original['state']['depth_write'],1)
                self.assertEqual(adapted['state']['depth_write'],0)
                self.assertEqual(adapted['shadow_rgba'],(0,40,70,172))
                self.assertEqual(adapted['texture']['format'],3)
                # All derived IA8 intensity texels stay white. The only alpha
                # levels are those present in the original 4-bit mask.
                self.assertTrue(all(v==255 for v in adapted['texture']['data'][1::2]))
                self.assertTrue(all(v%17==0 for v in adapted['texture']['data'][::2]))
            else:self.assertEqual(original,adapted)

    @unittest.skipUnless((DEFAULT/'archives/bianco0/mapobj/miniwindmilll.bmd').exists(),'Private donor cache unavailable')
    def test_column_density_reuses_only_original_crop_and_exact_stem(self):
        path=DEFAULT/'archives/bianco0/mapobj/miniwindmilll.bmd';parsed=static_model(path.read_bytes())
        cs,_=survey_material_chunks(path.parents[1],path,parsed['chunks'],'MiniWindmill','MiniWindmillL');mats=materials(cs)
        original=list(parsed['triangles']);detail=source_column_detail(path,parsed,mats,'MiniWindmill','MiniWindmillL')
        self.assertEqual(parsed['triangles'],original)
        self.assertEqual(detail['triangles'],56)
        self.assertEqual(detail['source_crop'],[210,1,16,96])
        self.assertEqual(detail['repeat_height'],600)
        self.assertEqual(sum(timber_column_triangle(mi,tri)for mi,tri in original),56)
        self.assertEqual((mats[-1]['texture']['width'],mats[-1]['texture']['height']),(16,96))
        from sa2_textures import decode_pixels
        donor=decode_pixels(mats[1]['texture']);derived=mats[-1]['texture']['data']
        # First RGBA8 texel is the original atlas pixel at(210,1), unchanged.
        self.assertEqual((derived[1],derived[32],derived[33],derived[0]),donor[256+210])
        self.assertIsNone(source_column_detail(path,parsed,mats,'Lamp','MiniWindmillL'))
        self.assertTrue(all(not timber_column_triangle(mi,tri)for mi,tri in original if mi==0))

    def test_late_nonwriting_shadow_keeps_receiver_and_nearer_objects(self):
        # Depth/alpha integration oracle: an alpha-zero fragment must not
        # reserve depth before the green receiver, nor erase it afterward.
        def render(draws):
            colour=(1.,1.,1.);depth=1.
            for z,rgb,alpha,writes in draws:
                if z>depth:continue
                colour=tuple(rgb[k]*alpha+colour[k]*(1-alpha)for k in range(3))
                if writes:depth=z
            return colour
        floor=(.6,(0.,1.,0.),1.,True)
        outside=(.5,(0.,.2,.4),0.,True)
        self.assertEqual(render([outside,floor]),(1.,1.,1.)) # Reproduces white quad.
        self.assertEqual(render([floor,(*outside[:3],False)]),(0.,1.,0.))
        dark=(.5,(0.,.2,.4),1.,False)
        self.assertEqual(render([floor,dark]),dark[1])
        nearer=(.4,(1.,0.,0.),1.,True)
        self.assertEqual(render([floor,nearer,dark]),nearer[1])


if __name__=='__main__':unittest.main()
