import struct
import tempfile
import unittest
from pathlib import Path
from native_roster import Archive


class ArchiveObjectBounds(unittest.TestCase):
    def test_pointer_fields_inside_rows_do_not_end_the_table(self):
        # Two references occur inside a row table; their destinations identify
        # the surrounding objects. Using field locations would truncate rows.
        payload=bytearray(0x80)
        struct.pack_into('>I',payload,0x20,0x10)
        struct.pack_into('>I',payload,0x2c,0x50)
        data=struct.pack('>8I',32+len(payload)+8,len(payload),2,0,0,0,0,0)+payload+struct.pack('>2I',0x20,0x2c)
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'fixture.dat';path.write_bytes(data)
            archive=Archive(path)
            self.assertEqual(archive.object_end(0x20),0x50)
            self.assertEqual((archive.object_end(0x20)-0x20)//24,2)


if __name__=='__main__':unittest.main()
