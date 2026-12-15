"""Synthetic import regressions; contains no game assets."""
import io
import math
from pathlib import Path
import struct
import unittest
import tempfile
from unittest.mock import patch
from sunshine_extract import exact, filesystem, rarc, safe_path, skip, yaz0
from sunshine_scene import collision, matrix, scene, transform
from sunshine_compile import ledges,material_chunks,prop_model_candidates


def col_fixture(index=2):
    b=bytearray(84)
    struct.pack_into('>4I',b,0,3,40,1,16)
    struct.pack_into('>4H4I',b,16,0x102,1,0,65535,76,82,83,0)
    struct.pack_into('>9f',b,40,0,0,0,0,0,10,10,0,0)
    struct.pack_into('>3H',b,76,0,1,index)
    b[82:84]=bytes((7,9))
    return bytes(b)


def scene_record(klass,name,params):
    k=klass.encode();n=name.encode()
    b=struct.pack('>IHH',0,0,len(k))+k+struct.pack('>HH',0,len(n))+n+params
    return struct.pack('>I',len(b))+b[4:]


class SunshineTests(unittest.TestCase):
    def test_companion_material_replaces_dummy_without_replacing_geometry(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'kibako.bmd';path.write_bytes(b'model')
            path.with_suffix('.bmt').write_bytes(b'donor material')
            base={'VTX1':b'vertices','SHP1':b'shapes','MAT3':b'dummy','TEX1':b'dummy texture'}
            with patch('sunshine_compile.chunks',return_value={'MAT3':b'wood material','TEX1':b'wood texture'}) as read:
                result,material=material_chunks(path,base)
            read.assert_called_once_with(b'donor material')
            self.assertEqual(result,dict(base,MAT3=b'wood material',TEX1=b'wood texture'))
            self.assertEqual(base['MAT3'],b'dummy')
            self.assertEqual(material,path.with_suffix('.bmt'))
            self.assertEqual(material_chunks(Path(folder)/'palm.bmd',base),(base,None))

    def test_palm_leaves_use_authored_model_before_class_alias(self):
        leaves=prop_model_candidates(dict(klass='Palm',model='palmLeaf'))
        self.assertEqual(leaves[0],'mapobj/palmLeaf.bmd')
        self.assertLess(leaves.index('mapobj/palmLeaf.bmd'),leaves.index('mapobj/palmnormal.bmd'))
        self.assertEqual(prop_model_candidates(dict(klass='Palm',model='palmNormal'))[0],'mapobj/palmNormal.bmd')
        self.assertIn('mapobj/kibako.bmd',prop_model_candidates(dict(klass='WoodBox',model='WoodBox')))

    def test_yaz_literals(self):
        data=b'Yaz0'+struct.pack('>I',5)+bytes(8)+b'\xf8hello'
        self.assertEqual(yaz0(data),b'hello')

    def test_yaz_overlapping_copy(self):
        data=b'Yaz0'+struct.pack('>I',8)+bytes(8)+b'\x80a\x50\x00'
        self.assertEqual(yaz0(data),b'a'*8)

    def test_yaz_bad_reference_and_truncation(self):
        for payload in (b'\0\x10\x10',b'\xffa',b'\0\0'):
            with self.assertRaises(ValueError):yaz0(b'Yaz0'+struct.pack('>I',8)+bytes(8)+payload)

    def test_source_paths_cannot_escape(self):
        for path in ('../a','/a','x/../../a','x\\a'):
            with self.assertRaises(ValueError):safe_path(path)
        self.assertEqual(str(safe_path('map/map.col')),'map/map.col')

    def test_ordered_stream_reads(self):
        stream=io.BytesIO(b'abcdefgh')
        skip(stream,3);self.assertEqual(exact(stream,3),b'def')
        with self.assertRaises(ValueError):exact(stream,3)
        with self.assertRaises(ValueError):skip(stream,-1)

    def test_fst_nested_directory_extent(self):
        names=b'\0data\0map.col\0'
        fst=struct.pack('>9I',0x1000000,0,3,0x1000001,0,3,6,0x8000,123)+names
        self.assertEqual(filesystem(fst),[dict(path='data/map.col',offset=0x8000,size=123)])
        broken=bytearray(fst);struct.pack_into('>I',broken,20,4)
        with self.assertRaises(ValueError):filesystem(broken)

    def test_collision_keeps_original_units_and_surface(self):
        vertices,faces=collision(col_fixture())
        self.assertEqual(vertices[2],(10,0,0))
        self.assertEqual(faces[0],dict(indices=(0,1,2),surface=0x102,sound=7,attributes=9,additional=None))

    def test_collision_rejects_invalid_indices_extents_and_nan(self):
        with self.assertRaises(ValueError):collision(col_fixture(3))
        with self.assertRaises(ValueError):collision(col_fixture()[:-1])
        broken=bytearray(col_fixture());struct.pack_into('>f',broken,40,float('nan'))
        with self.assertRaises(ValueError):collision(broken)

    def test_scene_recurses_only_authored_groups(self):
        child=scene_record('AmbColor','sun',bytes((10,20,30,255)))
        root=scene_record('MarScene','town',struct.pack('>2I',42,1)+child)
        result=scene(root)
        self.assertEqual(result['children'][0]['rgba'],(10,20,30,255))
        with self.assertRaises(ValueError):scene(root[:-1])

    def test_scene_prop_transform_and_names(self):
        params=struct.pack('>9f',100,200,300,0,90,0,2,2,2)
        params+=struct.pack('>H',3)+b'mgr'+struct.pack('>IH',0,4)+b'Palm'
        obj=scene(scene_record('Palm','tree',params))
        self.assertEqual(obj['position'],(100,200,300))
        self.assertEqual(obj['model'],'Palm')
        self.assertEqual(obj['scale'],(2,2,2))

    def test_transform_rotation_scale_then_translation(self):
        point=transform(matrix((10,20,30),(0,math.pi/2,0),(2,3,4)),(1,0,0))
        for a,b in zip(point,(10,20,28)):self.assertAlmostEqual(a,b)

    def test_rarc_rejects_truncated_tables(self):
        with self.assertRaises(ValueError):rarc(b'RARC'+struct.pack('>I',32)+bytes(24))

    def test_ledge_extraction_ignores_triangulation_diagonal(self):
        a,b,c,d=(0,0,0),(0,0,40),(40,0,0),(40,0,40)
        result=ledges([([a,b,c],(0,1,0),0,0),([c,b,d],(0,1,0),0,0)])
        self.assertEqual(len(result),4)
        for _,_,n in result:self.assertAlmostEqual(math.hypot(n[0],n[2]),1)

    def test_water_and_no_ledge_surfaces_do_not_create_grab_edges(self):
        points=[(0,0,0),(0,0,40),(40,0,0)]
        self.assertEqual(ledges([(points,(0,1,0),0x100,1)]),[])
        self.assertEqual(ledges([(points,(0,1,0),6,4)]),[])


if __name__=='__main__':unittest.main()
