"""Directional edge markers must agree with camera space, including rear goals."""
import shutil
import pathlib,subprocess,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[2]
class ObjectiveArrow(unittest.TestCase):
    @unittest.skipUnless(shutil.which('cc'), 'a C compiler is required')
    def test_camera_directions_and_safe_edges(self):
        source=r'''
#include "m3d_objective.h"
#include <assert.h>
int main(void) {
 M3dObjectiveArrow a;
 assert(!m3d_objective_edge(0,0,1,16.f/9,&a));
 assert(!m3d_objective_edge(.9f,.8f,1,16.f/9,&a));
 assert(m3d_objective_edge(2,0,1,16.f/9,&a)&&a.x>0&&a.dx==1&&a.y==0);
 assert(m3d_objective_edge(-2,0,1,16.f/9,&a)&&a.x<0&&a.dx==-1);
 assert(m3d_objective_edge(0,2,1,16.f/9,&a)&&a.y>0&&a.dy==1&&a.y<=112);
 assert(m3d_objective_edge(0,-2,1,16.f/9,&a)&&a.y<0&&a.dy==-1);
 /* A target behind/right stays right; dividing by signed w would flip it. */
 assert(m3d_objective_edge(.1f,0,-1,16.f/9,&a)&&a.x>0);
 assert(m3d_objective_edge(-.1f,0,-1,16.f/9,&a)&&a.x<0);
 assert(m3d_objective_edge(0,0,-1,16.f/9,&a)&&a.y<0);
 assert(m3d_objective_edge(1,1,0,16.f/9,&a)&&isfinite(a.x)&&isfinite(a.y));
 /* Actual projected camera coordinates already contain the aspect factor.
  * The same visual ray retains its angle across 4:3 and widescreen. */
 float ratios[]={73.f/60,4.f/3,16.f/9,21.f/9};
 for(int i=0;i<4;i++) {
  float r=ratios[i];assert(m3d_objective_edge(2/r,2,1,r,&a));
  assert(fabsf(a.dx-a.dy)<.00001f);
  assert(fabsf(a.x)<=a.half_width-24&&fabsf(a.y)<=216);
 }
 assert(!m3d_objective_edge(NAN,0,1,1,&a));
 assert(!m3d_objective_edge(0,1,1,0,&a));
}
'''
        with tempfile.TemporaryDirectory() as folder:
            p=pathlib.Path(folder);(p/'check.c').write_text(source)
            subprocess.run(['cc','-std=c11','-I',str(ROOT/'native/mac/world'),str(p/'check.c'),'-lm','-o',str(p/'check')],check=True,capture_output=True)
            subprocess.run([str(p/'check')],check=True,capture_output=True)
if __name__=='__main__':unittest.main()
