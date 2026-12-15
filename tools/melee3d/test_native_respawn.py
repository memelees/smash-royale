"""Sanitised regression of the real retail respawn queue and spawn-joint seam."""
import shutil,subprocess,tempfile,unittest
from pathlib import Path
from native_compatibility import ROOT

SOURCE=ROOT/'build/native-proof/melee-pc/src/melee'


def function(text,signature):
    start=text.index(signature);brace=text.index('{',start);depth=1;end=brace+1
    while depth:
        depth+=(text[end]=='{')-(text[end]=='}');end+=1
    return text[start:end]


@unittest.skipUnless(shutil.which('clang'),'clang required')
class RespawnTests(unittest.TestCase):
    def run_c(self,source):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder);(path/'check.c').write_text(source)
            subprocess.run(['clang','-O1','-g','-fsanitize=address,undefined','-I',str(ROOT/'native/mac'),str(path/'check.c'),'-o',str(path/'check')],check=True,capture_output=True,text=True)
            result=subprocess.run([str(path/'check')],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
    def test_offsets_keep_retail_values_and_joint_ids_for_all_expanded_seats(self):
        self.run_c('''#include "m3d_respawn.h"
#include <assert.h>
int main(void){const float original[]={0,16,-16,32,0,0};
for(unsigned i=0;i<32;i++){
 float x=m3d_respawn_offset(i);assert(x>=-32&&x<=32);
 unsigned joint=m3d_respawn_joint(i);assert(joint>=4&&joint<=9);
 if(i<6){assert(x==original[i]);assert(joint==i+4);}}
return 0;}''')
    @unittest.skipUnless((SOURCE/'gm/gm_1601.c').is_file(),'native engine checkout required')
    def test_actual_queue_and_stage_functions_with_poisoned_outputs(self):
        queue=function((SOURCE/'gm/gm_1601.c').read_text(),'s32 fn_80167638(')
        stage=function((SOURCE/'gr/stage.c').read_text(),'void Stage_80224E38(')
        self.run_c('''#include "m3d_respawn.h"
#include <assert.h>
#include <math.h>
typedef int s32;typedef signed char s8;
#define PAD_STACK(x)
typedef struct {float x,y,z;}Vec3;
struct {struct {int b4;}unk8C;}stage_info;
typedef struct {struct {int x8,x9;}fighters[32];}VsSceneState;
static VsSceneState state;static int free_index,missing;
static int get_idx(void){return free_index;}
static int Player_GetPlayerCharacter(int slot){return slot;}
static VsSceneState* gmVs_GetSceneState(void){return &state;}
static int Ground_801C2D24(unsigned joint,Vec3* p){
 assert(joint>=4&&joint<=9);if(missing)return 0;
 *p=(Vec3){joint*10,0,0};return 1;}
static int m3d_ArenaMeshActive(void){return 0;}
static void m3d_ArenaMeshSpawn(Vec3* p){}
'''+stage+'\n'+queue+'''
int main(void){for(missing=0;missing<2;missing++)for(int flag=0;flag<2;flag++)for(int i=0;i<32;i++){
 free_index=i;stage_info.unk8C.b4=flag;Vec3 p={NAN,NAN,NAN},offset=p;
 fn_80167638(i,&p,&offset);
 assert(isfinite(p.x)&&isfinite(p.y)&&isfinite(p.z));
 assert(isfinite(offset.x)&&fabsf(offset.x)<=32&&offset.y==0&&offset.z==0);
 if(missing)assert(p.x==0&&p.y==0&&p.z==0);
 if(!flag){assert(state.fighters[i].x8==144);assert(state.fighters[i].x9==i);}
}return 0;}''')


if __name__=='__main__':unittest.main()
