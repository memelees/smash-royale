"""Real libffi callback registry: long sessions, stable ABIs and fail-closed IDs."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
NATIVE = ROOT / 'native/mac'

# The signatures are real callable functions, not invented function pointers.
# A long match session eventually observes callbacks from the whole roster.
COUNT = 2300
FUNCTIONS = '\n'.join(
    f'static void fighter_{i}(void* p) {{ *(unsigned*)p += {i + 1}; }}'
    for i in range(COUNT)
)
TABLE = ','.join(f'(void(*)(void))fighter_{i}' for i in range(COUNT))
HARNESS = r'''
#include "m3d_native_calls.h"
#include "gw_ppc.h"
#include <assert.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
unsigned char* gw_mem1;
uint32_t gw_mem1_size = 0x4000000;
void gw_panic(const char* format, ...) {
    va_list args; va_start(args, format); vfprintf(stderr, format, args); va_end(args);
    fputc('\n', stderr); exit(42);
}
void m3d_guest_touch(const void* p, size_t n, int write) { abort(); }
void* m3d_guest_address(const void* p, size_t n) { abort(); }
uint32_t m3d_guest_encode_buffer(const void* p) { abort(); }
''' + FUNCTIONS + '\nstatic void (*roster[])(void)={' + TABLE + r'''};
static uint32_t handles[2300][2];
static uint8_t predicate(void* p) { return *(unsigned*)p == 123; }
static void interaction(void* a, void* b) { *(unsigned*)a += *(unsigned*)b; }
static void sentinel(void* p) { ++*(unsigned*)p; }
static void load_roster(void* p) {
    /* Registration during an active libffi invocation must leave both its
     * ffi_cif argument array and the retained Entry* valid. */
    for(unsigned kind=0;kind<2;++kind)for(unsigned i=0;i<2300;++i)
        handles[i][kind]=m3d_native_callback_encode_kind(roster[i],kind?6:1);
    *(unsigned*)p += 7;
}
int main(int argc,char** argv) {
    unsigned value=0, other=123;
    const uint32_t object=0x82000100, effect=0x82000200, second=0x82000300;
    m3d_native_bind_object(object,&value,1);
    m3d_native_bind_object(effect,&value,6);
    m3d_native_bind_object(second,&other,6);
    gw_ppc_ctx cpu={0};cpu.gpr[3]=object;
    uint32_t first=m3d_native_callback_encode((void(*)(void))load_roster);
    if(argc>1 && !strcmp(argv[1],"invalid-address")) {
        struct M3dNativeCall bad={.guest_address=first+0x100000,.function=(void(*)(void))sentinel,.result=M3D_VOID};
        m3d_native_register(&bad);return 1;
    }
    assert(m3d_native_invoke(first,&cpu) && value==7);
    assert(m3d_native_invocations(first)==1);
    assert(first>=0x84000000); /* never aliases module/heap/object-view memory */
    uint32_t checkpoint=m3d_native_callback_encode((void(*)(void))sentinel);
    for(unsigned match=0;match<12;++match)for(unsigned kind=0;kind<2;++kind)
        for(unsigned i=0;i<2300;++i) {
            uint32_t address=m3d_native_callback_encode_kind(roster[i],kind?6:1);
            assert(address==handles[i][kind]);
            assert(m3d_native_callback_decode_kind(address,kind?6:1)==roster[i]);
            assert(m3d_native_is_bound(address));
        }
    /* No new callback identities are consumed by repeated matches. */
    uint32_t pred=m3d_native_callback_encode_typed((void(*)(void))predicate,6,M3D_U8,1);
    assert(pred==checkpoint+4);
    uint32_t pair=m3d_native_callback_encode_typed((void(*)(void))interaction,6,M3D_VOID,2);
    if(argc>1) {
        if(!strcmp(argv[1],"kind"))m3d_native_callback_decode_kind(handles[0][1],1);
        if(!strcmp(argv[1],"result"))m3d_native_callback_decode_typed(pred,6,M3D_VOID,1);
        if(!strcmp(argv[1],"arity"))m3d_native_callback_decode_typed(pair,6,M3D_VOID,1);
        if(!strcmp(argv[1],"unaligned"))m3d_native_callback_decode_kind(first+1,1);
        if(!strcmp(argv[1],"unregistered"))m3d_native_callback_decode_kind(pair+4,1);
        if(!strcmp(argv[1],"stale-object")) {
            m3d_native_unbind_object(effect);cpu.gpr[3]=effect;
            m3d_native_invoke(handles[0][1],&cpu);
        }
        return 1;
    }
    /* Saved callbacks still invoke the correct implementation and ABI after
     * several reallocations; wrong object kinds never become interchangeable. */
    for(unsigned kind=0;kind<2;++kind)for(unsigned i=0;i<2300;++i) {
        value=0;cpu.gpr[3]=kind?effect:object;
        assert(m3d_native_invoke(handles[i][kind],&cpu)&&value==i+1);
        assert(m3d_native_invocations(handles[i][kind])==1);
    }
    cpu.gpr[3]=second;assert(m3d_native_invoke(pred,&cpu)&&cpu.gpr[3]==1);
    other=0;cpu.gpr[3]=second;assert(m3d_native_invoke(pred,&cpu)&&cpu.gpr[3]==0);
    other=10;value=5;cpu.gpr[3]=effect;cpu.gpr[4]=second;
    assert(m3d_native_invoke(pair,&cpu)&&value==15);
    /* An engine registration supersedes the generated encoding, but an old
     * generated identity retained by an existing motion table remains valid. */
    struct M3dNativeCall known={.guest_address=0x80003200,.function=roster[0],
        .result=M3D_VOID,.argument_count=1,.arguments={M3D_OBJECT},.object_kinds={6}};
    m3d_native_register(&known);
    assert(m3d_native_callback_encode_kind(roster[0],6)==known.guest_address);
    assert(m3d_native_callback_encode_kind(roster[0],1)==handles[0][0]);
    assert(m3d_native_callback_decode_kind(handles[0][1],6)==roster[0]);
    assert(m3d_native_event_pointer(known.guest_address,6)==roster[0]);
    assert(m3d_native_event_pointer(known.guest_address,1)==NULL);
    assert(m3d_native_callback_decode_kind(0x80b00000,1)==NULL);
    assert(m3d_native_callback_encode(NULL)==0);
    puts("callback registry: 4600 typed callbacks, 12 repeated rosters and reentrant growth passed");
    return 0;
}
'''


@unittest.skipUnless(shutil.which('clang'), 'clang required')
class NativeCallbackRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='m3d-callback-registry-')
        path = Path(cls.tmp.name)
        # Only the CPU register shape is needed; no private extracted engine is
        # required to compile and exercise the actual checked libffi adapter.
        (path / 'gw_ppc.h').write_text(
            '#include <stdint.h>\n'
            'typedef struct gw_ppc_ctx {uint32_t gpr[32];'
            'union {double d;uint64_t bits;}fpr[32];} gw_ppc_ctx;\n'
        )
        (path / 'check.c').write_text(HARNESS)
        cls.exe = path / 'check'
        result = subprocess.run([
            'clang', '-std=c11', '-O1', '-g', '-fsanitize=address,undefined',
            '-I'+str(NATIVE), '-I'+str(path), str(path / 'check.c'),
            str(NATIVE / 'm3d_native_calls.c'), '-lffi', '-o', str(cls.exe),
        ], capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stderr)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_many_matches_keep_stable_callbacks_and_abis(self):
        result = subprocess.run([str(self.exe)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_generated_identity_dispatches_through_real_ppc_indirect_branches(self):
        runtime = ROOT / 'build/native-proof/mac-runtime'
        if not (runtime / 'gw_ppc.c').exists():
            self.skipTest('staged PPC interpreter required')
        source = '#include "test_interpreter.h"\n'
        source += r'''
#include <assert.h>
int main(void) {
    m3d_guest_init();
    m3d_guest_region(0x80300000,0x1000);
    m3d_guest_region(0x81fe0000,0x20000);
    gw_ppc_add_code_range(0x80300000,0x80301000);
    gw_ppc_set_bridge(resolve,NULL,0,0);
    struct NativeValue value={0,NULL};
    uint32_t object=0x82000100, args[]={object};
    m3d_native_bind_object(object,&value,6);
    uint32_t callback=m3d_native_callback_encode_kind((void(*)(void))bump_native_value,6);
    assert(callback>=0x84000000);
    for(unsigned linked=0;linked<2;++linked) {
        uint32_t words[12];unsigned n=0;
        if(linked) { words[n++]=0x7c0802a6; } /* mflr r0 */
        words[n++]=0x3d800000|(callback>>16); /* lis r12,callback@h */
        words[n++]=0x618c0000|(callback&65535); /* ori r12,r12,callback@l */
        words[n++]=0x7d8903a6; /* mtctr r12 */
        words[n++]=0x4e800420|linked; /* bctr / bctrl */
        if(linked) { words[n++]=0x7c0803a6;words[n++]=0x4e800020; } /* mtlr r0;blr */
        for(unsigned i=0;i<n;++i)gw_w32((void*)(uintptr_t)(0x80300000+4*i),words[i]);
        gw_ppc_call(0x80300000,args,1,0,0x81fff000);
        assert(value.value==linked+1);
    }
    assert(m3d_native_invocations(callback)==2);
    return 0;
}
'''
        path = Path(self.tmp.name) / 'interpreter'
        path.mkdir()
        (path / 'ppc.c').write_text(source)
        compiled = subprocess.run([
            'clang','-std=c11','-O2','-ffunction-sections','-fdata-sections',
            '-Wno-incompatible-function-pointer-types','-I'+str(runtime),'-I'+str(NATIVE),
            str(runtime/'gw_ppc.c'),str(runtime/'gw_mex_ftfunction.c'),
            str(NATIVE/'m3d_guest_memory.c'),str(NATIVE/'m3d_native_calls.c'),
            str(path/'ppc.c'),'-lffi','-Wl,-dead_strip','-o',str(path/'ppc'),
        ], capture_output=True, text=True)
        self.assertEqual(compiled.returncode, 0, compiled.stderr)
        result = subprocess.run([str(path/'ppc')], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_invalid_contracts_and_identities_fail_closed_after_growth(self):
        for mode, message in [
            ('kind', 'Native callback object kind mismatch'),
            ('result', 'Native callback signature mismatch'),
            ('arity', 'Native callback signature mismatch'),
            ('unaligned', 'Unregistered native callback identity'),
            ('unregistered', 'Unregistered native callback identity'),
            ('invalid-address', 'Native engine address overlaps callback identity namespace'),
            ('stale-object', 'Stale native object handle'),
        ]:
            with self.subTest(mode=mode):
                result = subprocess.run([str(self.exe), mode], capture_output=True, text=True)
                self.assertEqual(result.returncode, 42, result.stdout + result.stderr)
                self.assertIn(message, result.stderr)


if __name__ == '__main__':
    unittest.main()
