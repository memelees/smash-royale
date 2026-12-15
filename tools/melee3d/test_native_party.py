"""Compile and exercise the exact C party rules used by the native game."""
import shutil
import pathlib,subprocess,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[2]
class PartyRules(unittest.TestCase):
    @unittest.skipUnless(shutil.which('cc'), 'a C compiler is required')
    def test_native_rules(self):
        source=r'''
#include "m3d_party_rules.h"
#include <assert.h>
#include <stdio.h>
static void setup(M3dPartyRules* s,int mode){
 m3d_party_reset(s,mode,18000,60,2700,14400);
 for(int j=0;j<32;j++)s->tokens[j]=(M3dPartyPoint){10000+j*100,0,0};
}
int main(void){
 M3dPartyRules s;M3dPartyBody p[M3D_PARTY_PLAYERS]={0};
 setup(&s,M3D_PARTY_HILL);p[0]=(M3dPartyBody){{0,0,0},1,1};
 for(int i=0;i<59;i++)m3d_party_step(&s,p);assert(s.score[0]==0);
 m3d_party_step(&s,p);assert(s.score[0]==1&&s.owner==0);
 p[1]=(M3dPartyBody){{10,0,0},1,1};
 for(int i=0;i<120;i++)m3d_party_step(&s,p);assert(s.score[0]==1&&s.score[1]==0&&s.owner==-1&&s.occupants==2);
 p[1].pos.y=60;for(int i=0;i<60;i++)m3d_party_step(&s,p);assert(s.score[0]==2&&s.owner==0);
 p[1].pos.y=-20;for(int i=0;i<60;i++)m3d_party_step(&s,p);assert(s.score[0]==3);
 p[0].active=0;for(int i=0;i<60;i++)m3d_party_step(&s,p);assert(s.score[0]==3&&s.owner==-1);
 p[0].active=1;s.limit=4;for(int i=0;i<60;i++)m3d_party_step(&s,p);assert(s.finished&&s.winner==0);
 int tick=s.tick;for(int i=0;i<100;i++)m3d_party_step(&s,p);assert(s.score[0]==4&&s.tick==tick);
 setup(&s,M3D_PARTY_HILL);s.duration=1;m3d_party_step(&s,p);assert(s.finished&&s.winner==-1);
 setup(&s,M3D_PARTY_COLLECT);memset(p,0,sizeof p);s.tokens[0]=(M3dPartyPoint){0,0,0};
 p[4]=(M3dPartyBody){{7,0,0},1,1};p[15]=(M3dPartyBody){{2,0,0},1,1};m3d_party_step(&s,p);
 assert(s.score[15]==1&&s.coins[15]==1&&s.score[4]==0&&s.respawn[0]==720);
 for(int i=0;i<720;i++)m3d_party_step(&s,p);assert(s.score[15]==1);
 m3d_party_step(&s,p);assert(s.score[15]==2);
 setup(&s,M3D_PARTY_COLLECT);s.tokens[0]=(M3dPartyPoint){0,30,0};m3d_party_step(&s,p);assert(!s.score[15]);
 setup(&s,M3D_PARTY_COLLECT);s.tokens[0]=(M3dPartyPoint){0,0,0};p[15].blocked_tokens=p[4].blocked_tokens=1;
 m3d_party_step(&s,p);assert(!s.coins[15]&&!s.coins[4]);
 setup(&s,M3D_PARTY_SURVIVAL);s.storm_start=100;s.storm_end=20;s.storm_radius=100;s.storm_duration=600;
 memset(p,0,sizeof p);p[0]=(M3dPartyBody){{90,0,0},1,1};p[1]=(M3dPartyBody){{0,0,0},0,1};
 for(int i=0;i<1200;i++)m3d_party_step(&s,p);assert(s.storm_radius==100&&!s.finished&&!s.outside[0]);
 for(int i=0;i<300;i++)m3d_party_step(&s,p);assert(fabsf(s.storm_radius-60)<.001&&!s.finished&&s.outside[0]>0);
 p[0].pos.x=0;m3d_party_step(&s,p);assert(!s.outside[0]);
 p[0].pos.x=1000;for(int i=0;i<360;i++)m3d_party_step(&s,p);assert(s.outside[0]==360);
 p[0].alive=p[0].active=0;m3d_party_step(&s,p);assert(s.finished&&s.winner==1);
 setup(&s,M3D_PARTY_HILL);memset(p,0,sizeof p);p[31]=(M3dPartyBody){{0,0,0},1,1};
 for(int i=0;i<60;i++)m3d_party_step(&s,p);assert(s.score[31]==1&&s.owner==31);
 p[16]=(M3dPartyBody){{0,0,0},1,1};m3d_party_step(&s,p);assert(s.owner==-1&&s.occupants==2);
 setup(&s,M3D_PARTY_COLLECT);memset(p,0,sizeof p);p[31]=(M3dPartyBody){{0,0,0},1,1};s.tokens[31]=(M3dPartyPoint){0,0,0};
 m3d_party_step(&s,p);assert(s.score[31]==1&&s.respawn[31]==720);
 setup(&s,M3D_PARTY_SURVIVAL);s.tick=120;memset(p,0,sizeof p);p[31].alive=1;m3d_party_step(&s,p);assert(s.finished&&s.winner==31);
 setup(&s,M3D_PARTY_BATTLE);m3d_party_step(&s,p);assert(s.tick==0&&!s.finished);
 /* Hill rules beyond solo hold. */
 setup(&s,M3D_PARTY_HILL);s.hill_rule=M3D_HILL_SHARED;memset(p,0,sizeof p);p[0]=(M3dPartyBody){{0,0,0},1,1};p[1]=(M3dPartyBody){{10,0,0},1,1};
 for(int i=0;i<60;i++)m3d_party_step(&s,p);assert(s.score[0]==1&&s.score[1]==1&&s.occupants==2);
 setup(&s,M3D_PARTY_HILL);s.hill_rule=M3D_HILL_SPLIT;
 for(int i=0;i<120;i++)m3d_party_step(&s,p);assert(s.score[0]==1&&s.score[1]==1);
 p[1].pos.x=500;for(int i=0;i<60;i++)m3d_party_step(&s,p);assert(s.score[0]==2&&s.score[1]==1);
 setup(&s,M3D_PARTY_HILL);s.hill_rule=M3D_HILL_BRAWL;s.hill_count=2;s.hills[1]=(M3dPartyPoint){500,0,0};
 p[1].pos.x=500;m3d_party_step(&s,p);assert(s.on_hill[0]==0&&s.on_hill[1]==1&&s.hill_occupants[1]==1);
 p[0].dealt=25;m3d_party_step(&s,p);assert(s.score[0]==2);              /* 25% dealt on a hill = 2.5 points */
 p[1].pos.x=2000;p[1].dealt=50;m3d_party_step(&s,p);assert(s.score[1]==0&&s.away[1]==1);  /* damage off a hill pays nothing */
 p[0].kos=1;m3d_party_step(&s,p);assert(s.score[0]==7);                /* +5 for a KO on a hill */
 s.score[0]=40;p[0].falls=1;m3d_party_step(&s,p);assert(s.score[0]==30); /* KO'd: lose a quarter */
 for(int i=0;i<897;i++)m3d_party_step(&s,p);assert(s.away[1]==900);
 p[1].pos.x=500;m3d_party_step(&s,p);assert(s.away[1]==0);
 puts("party C rules: scoring, contention, stacked floors, pickups, respawn, grace, shrink, elimination, ties, reset, shared/split/brawl hills PASS");
}
'''
        with tempfile.TemporaryDirectory() as temp:
            p=pathlib.Path(temp);(p/'rules.c').write_text(source)
            subprocess.run(['cc','-std=c11','-I',str(ROOT/'native/mac/world'),str(p/'rules.c'),'-o',str(p/'rules')],check=True,capture_output=True,text=True)
            result=subprocess.run([str(p/'rules')],check=True,capture_output=True,text=True)
            self.assertIn('PASS',result.stdout)
if __name__=='__main__':unittest.main()
