"""Exercise the exact hole classifier used at native map load."""
import shutil
import pathlib,subprocess,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[2]

class Holes(unittest.TestCase):
 @unittest.skipUnless(shutil.which('cc'), 'a C compiler is required')
 def test_preserves_outer_edges_and_rejects_unsafe_caps(self):
  source=r'''
#include "m3d_holes.h"
#include <assert.h>
#include <stdio.h>
static M3dHolePoint p(float x,float z){return (M3dHolePoint){x,24,z};}
int main(void){
 M3dHoleEdge e[32];M3dHole h[8];int n=0;
 /* Outer boundary winds clockwise; the inner boundary winds anticlockwise. */
 M3dHolePoint outer[]={p(-30,-30),p(-30,30),p(30,30),p(30,-30)};
 M3dHolePoint inner[]={p(-6,-6),p(6,-6),p(6,6),p(-6,6)};
 for(int k=0;k<4;k++){e[n++]=m3d_hole_edge(outer[k],outer[(k+1)%4]);e[n++]=m3d_hole_edge(inner[k],inner[(k+1)%4]);}
 assert(m3d_holes_find(e,n,h,8,0)==1&&h[0].count==4&&fabsf(h[0].center.x)<.001f);
 /* A large bounded courtyard remains open. */
 n=0;for(int k=0;k<4;k++){M3dHolePoint a=inner[k],b=inner[(k+1)%4];a.x*=5;a.z*=5;b.x*=5;b.z*=5;e[n++]=m3d_hole_edge(a,b);}
 assert(m3d_holes_find(e,n,h,8,0)==0);
 /* An open seam and an underground opening are not small closed holes. */
 n=0;for(int k=0;k<3;k++)e[n++]=m3d_hole_edge(inner[k],inner[k+1]);assert(m3d_holes_find(e,n,h,8,0)==0);
 n=0;for(int k=0;k<4;k++)e[n++]=m3d_hole_edge(inner[k],inner[(k+1)%4]);assert(m3d_holes_find(e,n,h,8,25)==0);
 /* Reject non-manifold junctions rather than bridging unrelated surfaces. */
 n=0;for(int k=0;k<4;k++)e[n++]=m3d_hole_edge(inner[k],inner[(k+1)%4]);e[n++]=m3d_hole_edge(inner[0],p(7,7));assert(m3d_holes_find(e,n,h,8,0)==0);
 puts("PASS");
}'''
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t);(p/'holes.c').write_text(source)
   subprocess.run(['cc','-std=c11','-I',str(ROOT/'native/mac/world'),str(p/'holes.c'),'-o',str(p/'holes')],capture_output=True,check=True)
   result=subprocess.run([str(p/'holes')],capture_output=True,text=True,check=True)
   self.assertIn('PASS',result.stdout)

if __name__=='__main__':unittest.main()
