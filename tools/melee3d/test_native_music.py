"""Exercise the production bounded RIFF loop parser with hostile chunk sizes."""
import shutil
import pathlib,subprocess,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[2]
class WaveLoop(unittest.TestCase):
    @unittest.skipUnless(shutil.which('cc'), 'a C compiler is required')
    def test_production_parser(self):
        source=r'''
#include "m3d_wave_loop.h"
#include <assert.h>
static void put(unsigned char* p,unsigned n){for(int i=0;i<4;i++)p[i]=n>>(i*8);}
int main(void){
 unsigned char wave[92]={0};size_t start=777,end=888;
 memcpy(wave,"RIFF",4);put(wave+4,84);memcpy(wave+8,"WAVEJUNK",8);put(wave+16,3);
 memcpy(wave+24,"smpl",4);put(wave+28,60);put(wave+32+28,1);put(wave+32+44,100);put(wave+32+48,199);
 assert(m3d_wave_loop(wave,92,2000,8,&start,&end)&&start==800&&end==1600);
 assert(!m3d_wave_loop(wave,91,2000,8,&start,&end));
 assert(!m3d_wave_loop(wave,92,1599,8,&start,&end));
 assert(!m3d_wave_loop(wave,92,2000,0,&start,&end));
 put(wave+32+40,1);assert(!m3d_wave_loop(wave,92,2000,8,&start,&end));put(wave+32+40,0);
 put(wave+32+44,300);assert(!m3d_wave_loop(wave,92,2000,8,&start,&end));put(wave+32+44,100);
 put(wave+32+48,0xffffffff);assert(!m3d_wave_loop(wave,92,2000,8,&start,&end));
 put(wave+28,0xffffffff);assert(!m3d_wave_loop(wave,92,2000,8,&start,&end));
 assert(!m3d_wave_loop(NULL,0,2000,8,&start,&end));
}
'''
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);(p/'loop.c').write_text(source)
            subprocess.run(['cc','-std=c11','-I',str(ROOT/'native/mac'),str(p/'loop.c'),'-o',str(p/'loop')],check=True,capture_output=True)
            subprocess.run([str(p/'loop')],check=True,capture_output=True)
