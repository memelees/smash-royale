"""Exercise the actual native turnip selector with every possible weighted draw."""
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
NATIVE = ROOT / 'build/native-proof/melee-pc'


def function(source, name):
    start = source.index(name + '(HSD_GObj* gobj)\n{')
    start = source.rfind('\n', 0, start) + 1
    end = source.index('\n}', start) + 2
    return source[start:end]


class PeachNativeSelection(unittest.TestCase):
    def test_all_draws_with_real_disc_attributes_and_optimized_compiler(self):
        compiler = next((shutil.which(f'gcc-{v}') for v in range(20, 12, -1)
                         if shutil.which(f'gcc-{v}')), None)
        commands = NATIVE / 'build/macos-proof/compile_commands.json'
        if not compiler or not commands.exists():
            self.skipTest('Requires the staged native Mac checkout and GCC')
        source = (NATIVE / 'src/melee/ft/kinds/ftPeach/ftpeachspeciallw.c').read_text()
        headers = source[:source.index('/* 11CE48 */')]
        selected = function(source, 'pickVeg') + '\n' + function(source, 'getVeg')
        harness = r'''
#include <assert.h>
static int draws[2], call_count;
s32 HSD_Randi(s32 bound) {
    int value = draws[call_count++];
    assert(call_count <= 2 && value >= 0 && value < bound);
    return value;
}
int main(void) {
    Fighter f = {0}; HSD_GObj g = {0}; ftPe_DatAttrs a = {0};
    g.user_data = &f; f.dat_attrs = &a;
    a.speciallw_item_table_count = 3; a.x14 = 128;
    a.speciallw_item_table[0].randi_max = 2;
    a.speciallw_item_table[0].kind = It_Kind_BombHei;
    a.speciallw_item_table[1].randi_max = 3;
    a.speciallw_item_table[1].kind = It_Kind_Dosei;
    a.speciallw_item_table[2].randi_max = 1;
    a.speciallw_item_table[2].kind = It_Kind_Sword;
    int counts[3] = {0};
    for (int chance = 0; chance < 128; ++chance) {
        for (int weighted = 0; weighted < 6; ++weighted) {
            draws[0] = chance; draws[1] = weighted; call_count = 0;
            ItemKind got = getVeg(&g);
            ItemKind want = chance ? It_Kind_Peach_Turnip :
                weighted < 2 ? It_Kind_BombHei :
                weighted < 5 ? It_Kind_Dosei : It_Kind_Sword;
            assert(got == want);
            assert(call_count == (chance ? 1 : 2));
            if (!chance) ++counts[weighted < 2 ? 0 : weighted < 5 ? 1 : 2];
        }
    }
    assert(counts[0] == 2 && counts[1] == 3 && counts[2] == 1);
    return 0;
}
'''
        entry = next(x for x in json.loads(commands.read_text())
                     if x['file'].endswith('ftpeachspeciallw.c'))
        args = shlex.split(entry['command'])
        args[0] = compiler
        args.remove('-fcolor-diagnostics')
        args.remove('-c')
        args.insert(1, '-I' + str(NATIVE / 'src/melee/ft/kinds/ftPeach'))
        args.remove('-DNDEBUG')  # Keep the independent harness assertions.
        with tempfile.TemporaryDirectory(prefix='m3d-peach-') as tmp:
            src, exe = Path(tmp) / 'selection.c', Path(tmp) / 'selection'
            src.write_text(headers + '\n' + selected + '\n' + harness)
            args[args.index('-o') + 1] = str(exe)
            args[-1] = str(src)
            result = subprocess.run(args, cwd=NATIVE, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run([str(exe)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
