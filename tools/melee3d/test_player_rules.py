"""Round-trip the actual C menu format and exercise 32-seat retail scoring."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from player_rules import encode,decode,validate,environment
from player_menu import read_options,read_request

ROOT=Path(__file__).resolve().parents[2]

class CustomRules(unittest.TestCase):
    @unittest.skipUnless(shutil.which('cc'), 'a C compiler is required')
    def test_native_wire_roundtrip_and_all_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            source=r'''
#include "m3d_settings.h"
int main(void){M3dSettings s;if(!bmr_read(stdin,&s))return 2;bmr_write(stdout,&s);return 0;}
'''
            (p/'roundtrip.c').write_text(source)
            subprocess.run(['cc','-std=c11','-I',str(ROOT/'native/mac'),str(p/'roundtrip.c'),'-o',str(p/'roundtrip')],check=True)
            rules=validate(dict(stocks=99,handicap=2,damage_ratio=20,stage_selection=4,stock_minutes=99,
                                friendly_fire=1,pause=0,score_display=1,sd_penalty=2,cpu_level=1,
                                gravity=25,move_speed=200,game_speed=150,item_mask=0,handicaps=[i%9+1 for i in range(32)]))
            for mode in ('hill','survival','coin','battle','time','stock','bonus'):
                raw=encode(mode,'veryhigh',5940,32,rules)
                output=subprocess.run([str(p/'roundtrip')],input=raw,text=True,capture_output=True,check=True).stdout
                self.assertEqual(raw,output)
                self.assertEqual(decode(output.split()),dict(mode=mode,items='veryhigh',seconds=5940,humans=32,rules=rules))
            raw=encode('stock','off',0,2,rules)
            state=p/'state';state.write_text(raw);self.assertEqual(read_options(state)['rules'],rules)
            state.write_text('host '+raw);self.assertEqual(read_request(state)['rules'],rules)
            for bad in (raw.rstrip(),raw+'extra\n',raw.replace('BMR2','BMR3'),raw.replace(' 99 ', ' 100 ',1),raw.replace(' 99 ', ' 4294967296 ',1),raw.replace(' 0 ', ' -1 ',1)):
                state.write_text(bad);self.assertIsNone(read_options(state))
                self.assertNotEqual(subprocess.run([str(p/'roundtrip')],input=bad,text=True,capture_output=True).returncode,0)

    def test_old_preferences_migrate_without_changing_existing_choices(self):
        self.assertEqual(decode('1 3 4 32'.split()),dict(mode='survival',items='high',seconds=900,humans=32))

    def test_hosted_auto_handicap_adjustments_survive_the_round(self):
        from player_rules import adjusted_handicaps
        self.assertIsNone(adjusted_handicaps('no completed round'))
        levels=[5]*32;levels[0]=4;levels[31]=6
        result=adjusted_handicaps('M3D RULE AUTO levels='+','.join(map(str,levels))+'\n',{'handicap':1})
        self.assertEqual(result['handicaps'],levels)
        self.assertEqual(result['handicap'],1)
        with self.assertRaises(ValueError):adjusted_handicaps('M3D RULE AUTO levels=4,6\n')

    def test_rules_are_explicit_and_defaults_are_retail_physics_and_level_nine(self):
        env=environment()
        self.assertEqual(env['MELEE3D_NATIVE_CPU_LEVEL'],'9')
        for key in ('GRAVITY','MOVE_SPEED','GAME_SPEED'):self.assertEqual(env['MELEE3D_NATIVE_'+key],'1.0')
        for rules in ({'cpu_level':0},{'stocks':100},{'gravity':24},{'game_speed':151},{'item_mask':-1},{'handicaps':[9]*31},{'pause':True},{'made_up':1}):
            with self.assertRaises(ValueError):validate(rules)

    def test_host_compatibility_covers_every_rule_and_handicap(self):
        from player_multiplayer import create,compatibility,validate as room_validate
        identity={'test':'owned-local-content'}
        invite=create(2,32,('sonic','link'),mode='stock',seconds=0,identity=identity,rules={'stocks':5,'cpu_level':7})
        with patch('player_multiplayer.local_identity',return_value=identity):room_validate(invite)
        base=compatibility(invite)
        for key,value in dict(stocks=6,handicap=2,damage_ratio=5,stage_selection=4,stock_minutes=10,friendly_fire=1,
                              pause=0,score_display=1,sd_penalty=2,cpu_level=9,gravity=50,move_speed=150,
                              game_speed=75,item_mask=0,handicaps=[4]*32).items():
            changed={**invite,'rules':{**invite['rules'],key:value}}
            self.assertNotEqual(base,compatibility(changed),key)

    @unittest.skipUnless(shutil.which('cc'), 'a C compiler is required')
    def test_native_time_stock_coin_bonus_and_sudden_death(self):
        source=r'''
#include "m3d_party_rules.h"
#include <assert.h>
int main(void){
 M3dPartyRules s;M3dPartyBody b[32]={0};
 b[0].present=b[31].present=b[0].alive=b[31].alive=1;
 m3d_party_reset(&s,M3D_PARTY_TIME,121,0,1,1);s.sd_penalty=2;
 b[0].kos=2;b[0].falls=2;b[0].self_destructs=1;b[31].kos=0;b[31].falls=1;
 for(int i=0;i<121;i++)m3d_party_step(&s,b);
 assert(s.score[0]==-1&&s.score[31]==-1&&s.sudden_death&&s.contenders==0x80000001u&&!s.finished);
 b[0].alive=0;m3d_party_step(&s,b);assert(s.finished&&s.winner==31);
 assert(m3d_match_time_score(2,2,1,0)==1&&m3d_match_time_score(2,2,1,1)==0);
 m3d_party_reset(&s,M3D_PARTY_TIME,1,0,1,1);s.sd_penalty=2;b[0].alive=1;b[0].kos=1;
 m3d_party_step(&s,b);assert(s.finished&&s.winner==31); /* -2 loses to -1, unused seats cannot win */
 m3d_party_reset(&s,M3D_PARTY_STOCK,121,0,1,1);b[0].stocks=5;b[31].stocks=3;
 for(int i=0;i<121;i++)m3d_party_step(&s,b);assert(s.finished&&s.winner==0);
 m3d_party_reset(&s,M3D_PARTY_STOCK,1,0,1,1);b[0].stocks=3;b[0].damage=50;b[31].damage=20;
 m3d_party_step(&s,b);assert(s.finished&&s.winner==31);
 m3d_party_reset(&s,M3D_PARTY_STOCK,0,0,1,1);for(int i=0;i<500;i++)m3d_party_step(&s,b);assert(!s.finished);
 b[31].alive=0;m3d_party_step(&s,b);assert(s.finished&&s.winner==0);
 b[31].alive=1;m3d_party_reset(&s,M3D_PARTY_COIN,1,0,1,1);s.score[31]=12;m3d_party_step(&s,b);assert(s.finished&&s.winner==31);
 m3d_party_reset(&s,M3D_PARTY_BONUS,1,0,1,1);s.score[0]=-800;s.score[31]=-900;m3d_party_step(&s,b);assert(s.finished&&s.winner==0);
 m3d_party_reset(&s,M3D_PARTY_TIME,0,0,1,1);for(int i=0;i<500;i++)m3d_party_step(&s,b);assert(!s.finished);
 return 0;
}'''
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder);(p/'rules.c').write_text(source)
            subprocess.run(['cc','-std=c11','-I',str(ROOT/'native/mac/world'),str(p/'rules.c'),'-o',str(p/'rules')],check=True)
            subprocess.run([str(p/'rules')],check=True)

if __name__=='__main__':unittest.main()
