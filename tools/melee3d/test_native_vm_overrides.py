"""Typed spatial adapters must intercept calls inside an original PPC module."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / 'build/native-proof/mac-runtime'


class OriginalBodyAdapters(unittest.TestCase):
    def test_direct_conditional_and_indirect_calls_and_original_body(self):
        if not shutil.which('clang') or not (RUNTIME / 'gw_ppc.c').exists():
            self.skipTest('Requires the staged native interpreter and clang')
        source = '#include "test_interpreter.h"\n'
        harness = r'''
#include <assert.h>
static unsigned override_calls;
static uint32_t replacement(void) { ++override_calls; return 222; }
int main(void) {
    uint32_t code = 0x80300000, target = code + 0x800;
    m3d_guest_init();
    m3d_guest_region(code, 0x1000);
    m3d_guest_region(0x81fe0000, 0x20000);
    gw_ppc_add_code_range(code, code + 0x1000);
    gw_w32((void*)(uintptr_t)target, 0x3860006f); /* li r3,111 */
    gw_w32((void*)(uintptr_t)(target+4), 0x4e800020);
    struct M3dNativeCall call = {target,(void(*)(void))replacement,M3D_U32,0};
    m3d_native_register(&call);
    for (unsigned variant = 0; variant < 6; ++variant) {
        uint32_t words[24]; unsigned n = 0;
        int linked = !(variant & 1);
        if (linked) {
            words[n++] = 0x9421fff0; words[n++] = 0x7c0802a6;
            words[n++] = 0x90010014;
        }
        if (variant < 2) {
            words[n] = 0x48000000 | ((target-(code+4*n))&0x03fffffc) | linked; ++n;
        } else if (variant < 4) {
            words[n] = 0x42800000 | ((target-(code+4*n))&0xfffc) | linked; ++n;
        } else {
            words[n++] = 0x3d800000 | (target>>16);
            words[n++] = 0x618c0000 | (target&0xffff);
            words[n++] = 0x7d8903a6;
            words[n++] = 0x4e800420 | linked;
        }
        if (linked) {
            words[n++] = 0x80010014; words[n++] = 0x7c0803a6;
            words[n++] = 0x38210010; words[n++] = 0x4e800020;
        }
        for (unsigned i=0;i<n;++i)gw_w32((void*)(uintptr_t)(code+4*i),words[i]);
        assert(gw_ppc_call(code,NULL,0,0,0x81fff000) == 222);
        assert(override_calls == variant+1);
        /* The adapter can enter the original body directly without recursion. */
        assert(gw_ppc_call(target,NULL,0,0,0x81fff000) == 111);
        assert(override_calls == variant+1);
    }
    return 0;
}
'''
        with tempfile.TemporaryDirectory(prefix='m3d-code-adapters-') as tmp:
            src, exe = Path(tmp)/'adapter.c', Path(tmp)/'adapter'
            src.write_text(source + '\n' + harness)
            args = ['clang','-std=c11','-O2','-ffunction-sections','-fdata-sections',
                    '-Wno-incompatible-function-pointer-types','-I'+str(RUNTIME),'-I'+str(ROOT/'native/mac'),
                    str(RUNTIME/'gw_ppc.c'), str(RUNTIME/'gw_mex_ftfunction.c'),
                    str(RUNTIME/'m3d_guest_memory.c'),str(RUNTIME/'m3d_native_calls.c'),
                    str(src),'-lffi','-Wl,-dead_strip','-o',str(exe)]
            compiled = subprocess.run(args,capture_output=True,text=True)
            self.assertEqual(compiled.returncode,0,compiled.stderr)
            result = subprocess.run([str(exe)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)


if __name__ == '__main__':
    unittest.main()
