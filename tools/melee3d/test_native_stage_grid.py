"""Actual native grid geometry and cursor policy, including incomplete installs."""
import shutil
import subprocess,tempfile,unittest
from pathlib import Path

class NativeStageGrid(unittest.TestCase):
 @unittest.skipUnless(shutil.which('cc'), 'a C compiler is required')
 def test_real_grid_policy_under_sanitizers(self):
  header=Path(__file__).resolve().parents[2]/'native/mac/m3d_stage_choices.h'
  with tempfile.TemporaryDirectory() as temporary:
   work=Path(temporary);source=work/'grid.c';binary=work/'grid'
   source.write_text('#include <assert.h>\n#include <math.h>\n#include "'+str(header)+'"\n'+r'''
int main(void) {
 unsigned full=(1u<<M3D_STAGE_CHOICES)-1;int order[]={0,3,4,5,1,2};
 for(int cell=0;cell<6;cell++) {
  float x,y;int choice=m3d_stage_grid_choice(cell,full);
  assert(choice==order[cell]);assert(m3d_stage_grid_center(choice,full,&x,&y));
  assert(m3d_stage_grid_hit(x,y,full)==choice);
  /* Every point inside a tile belongs to that photo, never a neighbour. */
  for(int i=-3;i<=3;i++)for(int j=-2;j<=2;j++)assert(m3d_stage_grid_hit(x+i,y+j,full)==choice);
 }
 assert(m3d_stage_grid_step(0,1,0,full)==3);
 assert(m3d_stage_grid_step(3,1,0,full)==4);
 assert(m3d_stage_grid_step(4,0,-1,full)==2);
 assert(m3d_stage_grid_step(2,-1,0,full)==1);
 assert(m3d_stage_grid_step(1,0,1,full)==3);
 assert(m3d_stage_grid_step(0,-1,0,full)==0);
 assert(m3d_stage_grid_step(0,0,1,full)==0);
 assert(m3d_stage_grid_step(0,0,0,full)==0);
 assert(m3d_stage_grid_hit(-5,-4.5,full)==-1);
 assert(m3d_stage_grid_hit(0,-7.9,full)==-1);
 assert(m3d_stage_grid_hit(24,14,full)==-1);
 float x,y;assert(!m3d_stage_grid_center(-1,full,&x,&y));
 /* Every supported availability mask compacts consistently and cannot pick a
    hidden stage. Missing maps do not change native gameplay identities. */
 for(unsigned mask=1;mask<=full;mask+=2) {
  int count=0;
  for(int cell=0;cell<6;cell++) {
   int choice=m3d_stage_grid_choice(cell,mask);
   if(choice<0)continue;count++;
   assert(mask&(1u<<choice));assert(m3d_stage_grid_center(choice,mask,&x,&y));
   assert(m3d_stage_grid_hit(x,y,mask)==choice);
   int dirs[4][2]={{-1,0},{1,0},{0,-1},{0,1}};
   for(int i=0;i<4;i++) {
    int to=m3d_stage_grid_step(choice,dirs[i][0],dirs[i][1],mask);
    assert(to>=0&&to<6&&(mask&(1u<<to)));
   }
  }
  assert(count==__builtin_popcount(mask));
 }
 assert(m3d_stage_cursor_axis(0)==0&&m3d_stage_cursor_axis(.17f)==0);
 assert(m3d_stage_cursor_axis(-.17f)==0);
 assert(fabsf(m3d_stage_cursor_axis(1)-.62f)<.0001f);
 assert(fabsf(m3d_stage_cursor_axis(-1)+.62f)<.0001f);
 assert(m3d_stage_cursor_axis(.3f)>0&&m3d_stage_cursor_axis(.3f)<.62f);
 assert(m3d_stage_cursor_clamp(900,27)==27);
 assert(m3d_stage_cursor_clamp(-900,19)==-19);
 assert(m3d_stage_choice_id(1)==9&&m3d_stage_choice_id(2)==4);
 for(int i=0;i<6;i++)if(i!=1&&i!=2)assert(m3d_stage_choice_id(i)==32);
 return 0;
}
''')
   subprocess.run(['cc','-std=c11','-fsanitize=address,undefined',str(source),'-o',str(binary)],check=True,capture_output=True)
   subprocess.run([str(binary)],check=True,capture_output=True)
if __name__=='__main__':unittest.main()
