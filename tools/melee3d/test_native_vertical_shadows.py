"""The real shadow override must project every 3D stage straight down."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from native_compatibility import ROOT

SOURCE=ROOT/'build/native-proof/melee-pc/src/melee/lb/lbshadow.c'

@unittest.skipUnless(shutil.which('clang') and SOURCE.is_file(), 'native engine and clang required')
class VerticalShadowTests(unittest.TestCase):
    def test_actual_projector_and_negative_control(self):
        source=SOURCE.read_text();start=source.index('        if (m3d_StageIs3D()) {');end=source.index('        lbVector_Diff',start);override=source[start:end]
        prefix='''#include <assert.h>\n#include <stdbool.h>\n#include <math.h>\ntypedef struct {float x,y,z;} Vec3;\nstatic bool spatial;static bool m3d_StageIs3D(void){return spatial;}\n'''
        main='''int main(void){
 for(int stage=0;stage<6;stage++){
  spatial=true;Vec3 lightPos={stage*17.0f,50,stage*-13.0f},lightDir={1,2,3};
  OVERRIDE
  Vec3 ray={lightDir.x-lightPos.x,lightDir.y-lightPos.y,lightDir.z-lightPos.z};
  assert(ray.x==0&&ray.z==0&&ray.y<0);

 }
 spatial=false;Vec3 lightPos={9,8,7},lightDir={1,2,3};
 OVERRIDE
 assert(lightPos.x==9&&lightPos.y==8&&lightPos.z==7&&lightDir.x==1);return 0;
}'''
        old='if(m3d_StageIs3D()){lightPos=(Vec3){5,100,3};lightDir=(Vec3){0};}'
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            for name,body,passed in (('vertical',override,True),('old-tilted',old,False)):
                c=root/(name+'.c');exe=root/name;c.write_text(prefix+main.replace('OVERRIDE',body))
                compiled=subprocess.run(['clang','-std=c11','-fsanitize=address,undefined',str(c),'-o',str(exe)],capture_output=True,text=True)
                self.assertEqual(compiled.returncode,0,compiled.stderr)
                result=subprocess.run([str(exe)],capture_output=True,text=True)
                self.assertEqual(result.returncode==0,passed,result.stderr)

if __name__=='__main__':unittest.main()
